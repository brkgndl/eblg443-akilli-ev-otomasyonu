"""AI tasarım kalıpları orkestratörü: LLMProvider + Tool Use + Guardrail akışı."""

from __future__ import annotations

from smart_home.ai_guardrails import GuardrailPipeline, build_default_guardrail_pipeline
from smart_home.ai_provider import LLMProvider, create_default_llm_provider
from smart_home.ai_tools import ToolRegistry, ToolResult, build_smart_home_tool_registry
from smart_home.config import HomeSystemConfig
from smart_home.facade import SmartHomeFacade


class AssistantResponse:
    """Akıllı ev asistanının kullanıcıya döndürdüğü son yanıt ve araç yürütme özeti."""

    def __init__(
        self,
        reply: str,
        executed_tools: list[ToolResult] | None = None,
        blocked: bool = False,
        provider_name: str = "",
    ) -> None:
        self.reply: str = reply
        self.executed_tools: list[ToolResult] = list(executed_tools or [])
        self.blocked: bool = blocked
        self.provider_name: str = provider_name


class SmartHomeAssistant:
    """Doğal dil komutlarını Guardrail ve Tool Use katmanlarıyla SmartHomeFacade üzerinde yürütür."""

    def __init__(
        self,
        facade: SmartHomeFacade,
        provider: LLMProvider | None = None,
        registry: ToolRegistry | None = None,
        guardrails: GuardrailPipeline | None = None,
    ) -> None:
        self._facade: SmartHomeFacade = facade
        self._provider: LLMProvider = (
            provider if provider is not None else create_default_llm_provider()
        )
        self._registry: ToolRegistry = (
            registry if registry is not None else build_smart_home_tool_registry(facade)
        )
        self._guardrails: GuardrailPipeline = (
            guardrails if guardrails is not None else build_default_guardrail_pipeline()
        )

    def get_provider_name(self) -> str:
        """Aktif dil modeli sağlayıcısının adını döndürür."""
        return self._provider.get_provider_name()

    def get_available_tools(self) -> list[str]:
        """Asistanın kullanabileceği kayıtlı araç adlarını döndürür."""
        return self._registry.list_tools()

    def _build_home_summary(self) -> str:
        power = self._facade.get_power_summary()
        return (
            f"Saat: {self._facade.get_current_time()} | "
            f"Güvenlik: {self._facade.get_security_mode().value} | "
            f"Toplam Güç: {power['total_watt']:.2f} W | "
            f"Odalar: {', '.join(self._facade.get_context().rooms.keys())}"
        )

    def handle_message(self, user_message: str) -> AssistantResponse:
        """Girdi -> LLM Planlama -> Araç Guardrail -> Tool Use -> Çıktı Guardrail akışını çalıştırır."""
        provider_name = self._provider.get_provider_name()

        # 1. Girdi Guardrail denetimi
        input_decision = self._guardrails.validate_input(user_message)
        if not input_decision.allowed:
            reply = self._guardrails.sanitize_output(f"[GUARDRAIL] {input_decision.reason}")
            return AssistantResponse(
                reply=reply,
                executed_tools=[],
                blocked=True,
                provider_name=provider_name,
            )

        # 2. Dil modeli sağlayıcısından yapılandırılmış araç planı alma
        try:
            llm_response = self._provider.plan_actions(
                user_message=user_message,
                home_summary=self._build_home_summary(),
                tool_schemas=self._registry.get_schemas(),
            )
        except (RuntimeError, OSError) as err:
            HomeSystemConfig.get_instance().log_event("AI Asistan", f"Sağlayıcı hatası: {err}")
            reply = self._guardrails.sanitize_output(f"Asistan yanıt üretemedi: {err}")
            return AssistantResponse(
                reply=reply,
                executed_tools=[],
                blocked=False,
                provider_name=provider_name,
            )

        # 3. Araç Guardrail denetimi ve Tool Use yürütme
        results: list[ToolResult] = []
        any_blocked = False
        reply_lines: list[str] = []

        for call in llm_response.tool_calls:
            tool_decision = self._guardrails.validate_tool_call(call, self._registry)
            if not tool_decision.allowed:
                any_blocked = True
                blocked_msg = f"[GUARDRAIL] {tool_decision.reason}"
                results.append(
                    ToolResult(tool_name=call.tool_name, success=False, output=blocked_msg)
                )
                reply_lines.append(blocked_msg)
                continue

            tool_result = self._registry.execute(call)
            results.append(tool_result)
            reply_lines.append(tool_result.output)
            HomeSystemConfig.get_instance().log_event(
                "AI Asistan",
                f"Araç çalıştırıldı [{call.tool_name}]: {'Başarılı' if tool_result.success else 'Hata'}",
            )

        if llm_response.direct_reply:
            reply_lines.append(llm_response.direct_reply)

        if not reply_lines:
            reply_lines.append("İstek işlendi ancak çalıştırılacak bir araç bulunamadı.")

        # 4. Çıktı Guardrail temizliği (PIN / gizli veri maskeleme)
        final_reply = self._guardrails.sanitize_output("\n".join(reply_lines))
        return AssistantResponse(
            reply=final_reply,
            executed_tools=results,
            blocked=any_blocked,
            provider_name=llm_response.provider_name or provider_name,
        )
