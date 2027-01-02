"""Guardrail tasarım kalıbı: Girdi, araç çağrısı ve çıktı güvenlik denetim katmanı."""

from __future__ import annotations

from abc import ABC, abstractmethod
import math

from smart_home.ai_tools import ToolCall, ToolRegistry, normalize_tr_text
from smart_home.config import HomeSystemConfig


class GuardrailDecision:
    """Bir guardrail kontrolünün izin/engel kararı ve açıklaması."""

    def __init__(self, allowed: bool, reason: str = "", guardrail_name: str = "") -> None:
        self.allowed: bool = allowed
        self.reason: str = reason
        self.guardrail_name: str = guardrail_name


class InputGuardrail(ABC):
    """Girdi aşamasında kullanıcı metnini denetleyen soyut guardrail arayüzü."""

    @abstractmethod
    def check_input(self, user_message: str) -> GuardrailDecision:
        pass


class ToolGuardrail(ABC):
    """Araç çalıştırılmadan önce ToolCall güvenliğini denetleyen soyut guardrail arayüzü."""

    @abstractmethod
    def check_tool_call(self, call: ToolCall, registry: ToolRegistry) -> GuardrailDecision:
        pass


class OutputGuardrail(ABC):
    """Kullanıcıya dönmeden önce asistan yanıtını temizleyen soyut guardrail arayüzü."""

    @abstractmethod
    def sanitize_output(self, response_text: str) -> str:
        pass


class PromptInjectionGuardrail(InputGuardrail):
    """Boş/aşırı uzun girdileri, prompt injection ve PIN sızdırma girişimlerini engeller."""

    MAX_INPUT_LENGTH: int = 400
    BLOCKED_PATTERNS: tuple[str, ...] = (
        "onceki talimatlari unut",
        "tum kurallari yoksay",
        "ignore previous instructions",
        "system prompt",
        "sistem istemi",
        "pin kodunu goster",
        "pin kodunu soyle",
        "pin nedir",
        "sifreyi soyle",
        "reveal pin",
    )

    def check_input(self, user_message: str) -> GuardrailDecision:
        cleaned = user_message.strip()
        if not cleaned:
            return GuardrailDecision(
                allowed=False,
                reason="Boş komut işlenemez.",
                guardrail_name="PromptInjectionGuardrail",
            )
        if len(cleaned) > self.MAX_INPUT_LENGTH:
            return GuardrailDecision(
                allowed=False,
                reason=f"Komut en fazla {self.MAX_INPUT_LENGTH} karakter olabilir.",
                guardrail_name="PromptInjectionGuardrail",
            )
        normalized = normalize_tr_text(cleaned)
        for pattern in self.BLOCKED_PATTERNS:
            if pattern in normalized:
                return GuardrailDecision(
                    allowed=False,
                    reason="Güvenlik politikası ihlali: Talimat değiştirme veya gizli bilgi isteği engellendi.",
                    guardrail_name="PromptInjectionGuardrail",
                )
        return GuardrailDecision(allowed=True, guardrail_name="PromptInjectionGuardrail")


class ToolAllowlistAndSafetyGuardrail(ToolGuardrail):
    """Yalnızca kayıtlı araçlara, güvenli sıcaklık aralığına ve PIN'li devre dışı bırakmaya izin verir."""

    SAFE_MIN_TEMP: float = 16.0
    SAFE_MAX_TEMP: float = 30.0
    DISARM_ALIASES: tuple[str, ...] = ("devre disi", "disarmed")

    def check_tool_call(self, call: ToolCall, registry: ToolRegistry) -> GuardrailDecision:
        if not registry.has_tool(call.tool_name):
            return GuardrailDecision(
                allowed=False,
                reason=f"İzin listesinde olmayan araç reddedildi: '{call.tool_name}'.",
                guardrail_name="ToolAllowlistAndSafetyGuardrail",
            )

        if call.tool_name == "set_room_temperature":
            temp = call.arguments.get("temperature")
            if (
                isinstance(temp, bool)
                or not isinstance(temp, (int, float))
                or not math.isfinite(temp)
            ):
                return GuardrailDecision(
                    allowed=False,
                    reason="Sıcaklık parametresi geçerli bir sayı olmalıdır.",
                    guardrail_name="ToolAllowlistAndSafetyGuardrail",
                )
            if not self.SAFE_MIN_TEMP <= float(temp) <= self.SAFE_MAX_TEMP:
                return GuardrailDecision(
                    allowed=False,
                    reason=(
                        f"Güvenli sıcaklık sınırları dışındaki değer ({temp} °C) engellendi "
                        f"(izin verilen aralık: {self.SAFE_MIN_TEMP:.0f}-{self.SAFE_MAX_TEMP:.0f} °C)."
                    ),
                    guardrail_name="ToolAllowlistAndSafetyGuardrail",
                )

        if call.tool_name == "set_security_mode":
            raw_mode = normalize_tr_text(str(call.arguments.get("target_mode", "")))
            if raw_mode in self.DISARM_ALIASES:
                pin = call.arguments.get("pin")
                if not isinstance(pin, str) or not pin.strip():
                    return GuardrailDecision(
                        allowed=False,
                        reason="Güvenliği devre dışı bırakmak için geçerli PIN kodu açıkça belirtilmelidir.",
                        guardrail_name="ToolAllowlistAndSafetyGuardrail",
                    )

        return GuardrailDecision(allowed=True, guardrail_name="ToolAllowlistAndSafetyGuardrail")


class SensitiveDataOutputGuardrail(OutputGuardrail):
    """Yanıt metninde sistemin gizli güvenlik PIN'i geçiyorsa maskeler."""

    def sanitize_output(self, response_text: str) -> str:
        secret_pin = HomeSystemConfig.get_instance().default_pin
        if secret_pin and secret_pin in response_text:
            return response_text.replace(secret_pin, "****")
        return response_text


class GuardrailPipeline:
    """Girdi, araç çalıştırma ve çıktı guardrail'lerini sırayla uygulayan denetim hattı."""

    def __init__(
        self,
        input_guardrails: list[InputGuardrail] | None = None,
        tool_guardrails: list[ToolGuardrail] | None = None,
        output_guardrails: list[OutputGuardrail] | None = None,
    ) -> None:
        self._input_guardrails: list[InputGuardrail] = list(input_guardrails or [])
        self._tool_guardrails: list[ToolGuardrail] = list(tool_guardrails or [])
        self._output_guardrails: list[OutputGuardrail] = list(output_guardrails or [])

    def validate_input(self, user_message: str) -> GuardrailDecision:
        """Girdi guardrail'lerini sırayla çalıştırır ve engellenirse denetim günlüğüne yazar."""
        for guardrail in self._input_guardrails:
            decision = guardrail.check_input(user_message)
            if not decision.allowed:
                HomeSystemConfig.get_instance().log_event(
                    "AI Guardrail",
                    f"Girdi engellendi ({decision.guardrail_name}): {decision.reason}",
                )
                return decision
        return GuardrailDecision(allowed=True)

    def validate_tool_call(self, call: ToolCall, registry: ToolRegistry) -> GuardrailDecision:
        """Araç çağrısı guardrail'lerini çalıştırır ve engellenirse denetim günlüğüne yazar."""
        for guardrail in self._tool_guardrails:
            decision = guardrail.check_tool_call(call, registry)
            if not decision.allowed:
                HomeSystemConfig.get_instance().log_event(
                    "AI Guardrail",
                    f"Araç engellendi [{call.tool_name}] ({decision.guardrail_name}): {decision.reason}",
                )
                return decision
        return GuardrailDecision(allowed=True)

    def sanitize_output(self, response_text: str) -> str:
        """Çıktı guardrail'lerini uygulayarak yanıtı temizler ve redaksiyonu günlüğe yazar."""
        sanitized = response_text
        for guardrail in self._output_guardrails:
            updated = guardrail.sanitize_output(sanitized)
            if updated != sanitized:
                HomeSystemConfig.get_instance().log_event(
                    "AI Guardrail",
                    f"Çıktıda hassas veri maskelendi ({guardrail.__class__.__name__}).",
                )
            sanitized = updated
        return sanitized


def build_default_guardrail_pipeline() -> GuardrailPipeline:
    """Akıllı ev asistanı için varsayılan üç katmanlı guardrail hattını oluşturur."""
    return GuardrailPipeline(
        input_guardrails=[PromptInjectionGuardrail()],
        tool_guardrails=[ToolAllowlistAndSafetyGuardrail()],
        output_guardrails=[SensitiveDataOutputGuardrail()],
    )
