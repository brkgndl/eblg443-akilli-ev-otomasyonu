"""Tool Use tasarım kalıbı: Akıllı ev araç tanımları, çağrıları ve kayıt defteri."""

from __future__ import annotations

from collections.abc import Callable
import math
import re
from typing import Any

from smart_home.facade import SecurityMode, SmartHomeFacade

_TR_FOLD_TABLE = str.maketrans("ÇĞİIÖŞÜçğıöşü", "cgiiosucgiosu")


def normalize_tr_text(text: str) -> str:
    """Türkçe büyük/küçük harf (İ/I/ı dâhil) ve boşluk farklarını güvenli biçimde normalize eder."""
    # Birleştirici nokta (\u0307) önce temizlenir, ardından Türkçe harfler ASCII küçük harfe indirgenir.
    cleaned = text.replace("\u0307", "").translate(_TR_FOLD_TABLE)
    cleaned = cleaned.lower().replace("\u0307", "")
    return re.sub(r"\s+", " ", cleaned).strip()


class ToolDefinition:
    """Dil modeline sunulan tek bir çalıştırılabilir araç tanımı ve parametre şeması."""

    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any] | None,
        handler: Callable[[dict[str, Any]], str],
    ) -> None:
        self.name: str = name
        self.description: str = description
        self.parameters: dict[str, Any] | None = parameters
        self.handler: Callable[[dict[str, Any]], str] = handler

    def to_schema(self) -> dict[str, Any]:
        """Araç tanımını dil modeli Function Calling şemasına dönüştürür."""
        schema: dict[str, Any] = {
            "name": self.name,
            "description": self.description,
        }
        if self.parameters:
            props = self.parameters.get("properties")
            if isinstance(props, dict) and props:
                params_copy: dict[str, Any] = {
                    "type": self.parameters.get("type", "object"),
                    "properties": props,
                }
                req = self.parameters.get("required")
                if isinstance(req, list) and req:
                    params_copy["required"] = req
                schema["parameters"] = params_copy
        return schema


class ToolCall:
    """Dil modelinin çalıştırmak üzere ürettiği yapılandırılmış araç çağrısı."""

    def __init__(self, tool_name: str, arguments: dict[str, Any] | None = None) -> None:
        self.tool_name: str = tool_name
        self.arguments: dict[str, Any] = dict(arguments) if arguments is not None else {}


class ToolResult:
    """Bir araç çağrısının çalıştırılma sonucu."""

    def __init__(self, tool_name: str, success: bool, output: str) -> None:
        self.tool_name: str = tool_name
        self.success: bool = success
        self.output: str = output


class ToolRegistry:
    """Tool Use kayıt defteri: Araç şemalarını tutar ve çağrıları güvenli biçimde yürütür."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        """Yeni bir araç tanımını kayıt defterine ekler."""
        self._tools[tool.name] = tool

    def has_tool(self, tool_name: str) -> bool:
        """Adı verilen aracın kayıtlı olup olmadığını döndürür."""
        return tool_name in self._tools

    def get_tool(self, tool_name: str) -> ToolDefinition:
        """Kayıtlı aracı döndürür; yoksa KeyError fırlatır."""
        if tool_name not in self._tools:
            raise KeyError(f"Kayıtlı araç bulunamadı: {tool_name}")
        return self._tools[tool_name]

    def list_tools(self) -> list[str]:
        """Kayıtlı tüm araç adlarını döndürür."""
        return list(self._tools.keys())

    def get_schemas(self) -> list[dict[str, Any]]:
        """Tüm kayıtlı araçların şema listesini döndürür."""
        return [tool.to_schema() for tool in self._tools.values()]

    def execute(self, call: ToolCall) -> ToolResult:
        """Verilen ToolCall nesnesini ilgili araç işleyicisi üzerinden çalıştırır."""
        if not self.has_tool(call.tool_name):
            return ToolResult(
                tool_name=call.tool_name,
                success=False,
                output=f"Bilinmeyen araç: {call.tool_name}",
            )
        tool = self._tools[call.tool_name]
        try:
            output = tool.handler(call.arguments)
            return ToolResult(tool_name=call.tool_name, success=True, output=output)
        except (KeyError, ValueError, TypeError) as err:
            return ToolResult(tool_name=call.tool_name, success=False, output=f"Hata: {err}")


def _require_str(args: dict[str, Any], key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise TypeError(f"'{key}' parametresi boş olmayan bir metin olmalıdır.")
    return value.strip()


def _require_bool(args: dict[str, Any], key: str, default: bool | None = None) -> bool:
    if key not in args:
        if default is not None:
            return default
        raise KeyError(f"Eksik parametre: {key}")
    value = args[key]
    if not isinstance(value, bool):
        raise TypeError(f"'{key}' parametresi mantıksal (bool) değer olmalıdır.")
    return value


def _require_number(args: dict[str, Any], key: str) -> float:
    if key not in args:
        raise KeyError(f"Eksik parametre: {key}")
    value = args[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TypeError(f"'{key}' parametresi geçerli bir sayı olmalıdır.")
    return float(value)


def _parse_security_mode(raw_mode: str) -> SecurityMode:
    """Metin olarak gelen güvenlik modunu Türkçe-duyarsız olarak SecurityMode değerine çevirir."""
    normalized = normalize_tr_text(raw_mode)
    mapping: dict[str, SecurityMode] = {
        "devre disi": SecurityMode.DISARMED,
        "disarmed": SecurityMode.DISARMED,
        "evde": SecurityMode.ARMED_HOME,
        "armed_home": SecurityMode.ARMED_HOME,
        "disarida": SecurityMode.ARMED_AWAY,
        "armed_away": SecurityMode.ARMED_AWAY,
    }
    if normalized not in mapping:
        raise ValueError(f"Geçersiz güvenlik modu: {raw_mode}")
    return mapping[normalized]


def build_smart_home_tool_registry(facade: SmartHomeFacade) -> ToolRegistry:
    """SmartHomeFacade yeteneklerini ToolRegistry üzerine araç olarak kaydeder."""
    registry = ToolRegistry()

    def handle_set_room_lights(args: dict[str, Any]) -> str:
        room_name = _require_str(args, "room_name")
        turn_on = _require_bool(args, "turn_on")
        return facade.set_room_lights(room_name, turn_on=turn_on)

    def handle_set_room_temperature(args: dict[str, Any]) -> str:
        room_name = _require_str(args, "room_name")
        temperature = _require_number(args, "temperature")
        use_legacy_ac = _require_bool(args, "use_legacy_ac", default=False)
        return facade.set_room_temperature(room_name, temperature, use_legacy_ac=use_legacy_ac)

    def handle_run_scenario(args: dict[str, Any]) -> str:
        scenario_name = _require_str(args, "scenario_name")
        return facade.run_scenario(scenario_name)

    def handle_set_security_mode(args: dict[str, Any]) -> str:
        mode = _parse_security_mode(_require_str(args, "target_mode"))
        pin_value = args.get("pin")
        if mode == SecurityMode.DISARMED:
            if not isinstance(pin_value, str) or not pin_value.strip():
                raise ValueError("Güvenliği devre dışı bırakmak için geçerli PIN kodu belirtilmelidir.")
            pin: str | None = pin_value.strip()
        elif pin_value is None:
            pin = None
        elif isinstance(pin_value, str):
            pin = pin_value.strip()
        else:
            raise TypeError("'pin' parametresi metin olmalıdır.")
        return facade.set_security_mode(mode, pin=pin)

    def handle_undo_last_action(args: dict[str, Any]) -> str:
        _ = args
        return facade.undo_last_action()

    def handle_get_power_summary(args: dict[str, Any]) -> str:
        _ = args
        summary = facade.get_power_summary()
        esik = "EŞİK AŞILDI" if summary["is_over_threshold"] else "Normal"
        return (
            f"Anlık Güç: {summary['total_watt']:.2f} W | "
            f"Saatlik Maliyet: {summary['hourly_cost_tl']:.2f} TL | "
            f"Uyarı Eşiği: {summary['warning_threshold_watt']:.2f} W ({esik})"
        )

    def handle_energy_report(args: dict[str, Any]) -> str:
        _ = args
        return facade.generate_energy_report()

    def handle_security_report(args: dict[str, Any]) -> str:
        _ = args
        return facade.generate_security_report()

    registry.register(
        ToolDefinition(
            name="set_room_lights",
            description="Belirtilen odadaki tüm lambaları açar veya kapatır.",
            parameters={
                "type": "object",
                "properties": {
                    "room_name": {"type": "string", "description": "Oda adı (Salon, Giriş, Yatak Odası)."},
                    "turn_on": {"type": "boolean", "description": "Açmak için true, kapatmak için false."},
                },
                "required": ["room_name", "turn_on"],
            },
            handler=handle_set_room_lights,
        )
    )
    registry.register(
        ToolDefinition(
            name="set_room_temperature",
            description="Belirtilen odadaki termostatın veya adaptörlü klimanın hedef sıcaklığını ayarlar.",
            parameters={
                "type": "object",
                "properties": {
                    "room_name": {"type": "string", "description": "Oda adı (Salon, Giriş, Yatak Odası)."},
                    "temperature": {"type": "number", "description": "Hedef sıcaklık (°C, 16-30 aralığında)."},
                    "use_legacy_ac": {"type": "boolean", "description": "Eski tip klima için true."},
                },
                "required": ["room_name", "temperature"],
            },
            handler=handle_set_room_temperature,
        )
    )
    registry.register(
        ToolDefinition(
            name="run_scenario",
            description="Kayıtlı makro senaryoyu çalıştırır (Eve Geliş veya Gece Modu).",
            parameters={
                "type": "object",
                "properties": {
                    "scenario_name": {"type": "string", "description": "Senaryo adı ('Eve Geliş' veya 'Gece Modu')."},
                },
                "required": ["scenario_name"],
            },
            handler=handle_run_scenario,
        )
    )
    registry.register(
        ToolDefinition(
            name="set_security_mode",
            description="Güvenlik modunu değiştirir (Devre Dışı, Evde, Dışarıda).",
            parameters={
                "type": "object",
                "properties": {
                    "target_mode": {"type": "string", "description": "Hedef mod ('Devre Dışı', 'Evde', 'Dışarıda')."},
                    "pin": {"type": "string", "description": "Devre Dışı modu için gereken güvenlik PIN kodu."},
                },
                "required": ["target_mode"],
            },
            handler=handle_set_security_mode,
        )
    )
    registry.register(
        ToolDefinition(
            name="undo_last_action",
            description="Kontrol panelinde çalıştırılan son komutu geri alır.",
            parameters=None,
            handler=handle_undo_last_action,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_power_summary",
            description="Evin anlık toplam güç tüketimi, saatlik maliyet ve eşik özetini döndürür.",
            parameters=None,
            handler=handle_get_power_summary,
        )
    )
    registry.register(
        ToolDefinition(
            name="generate_energy_report",
            description="Evin ayrıntılı enerji tüketim raporunu üretir.",
            parameters=None,
            handler=handle_energy_report,
        )
    )
    registry.register(
        ToolDefinition(
            name="generate_security_report",
            description="Evin ayrıntılı güvenlik ve denetim raporunu üretir.",
            parameters=None,
            handler=handle_security_report,
        )
    )

    return registry
