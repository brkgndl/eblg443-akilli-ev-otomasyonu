"""Dil modeli sağlayıcı arayüzü (LLMProvider), Gemini REST sarmalayıcısı ve yerel yedek sağlayıcı."""

from __future__ import annotations

from abc import ABC, abstractmethod
from http import client as http_client
import json
import os
import re
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from smart_home.ai_tools import ToolCall, normalize_tr_text


class LLMResponse:
    """Dil modelinden dönen yapılandırılmış araç çağrıları ve metin yanıtı."""

    def __init__(
        self,
        tool_calls: list[ToolCall] | None = None,
        direct_reply: str = "",
        provider_name: str = "",
    ) -> None:
        self.tool_calls: list[ToolCall] = list(tool_calls or [])
        self.direct_reply: str = direct_reply
        self.provider_name: str = provider_name


class LLMProvider(ABC):
    """Soyut dil modeli arayüzü: Farklı LLM arka uçlarını tek sözleşme altında toplar."""

    @abstractmethod
    def get_provider_name(self) -> str:
        pass

    @abstractmethod
    def plan_actions(
        self,
        user_message: str,
        home_summary: str,
        tool_schemas: list[dict[str, Any]],
    ) -> LLMResponse:
        pass


def _sanitize_gemini_declarations(tool_schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Gemini functionDeclarations kuralına göre boş properties/required alanlarını temizler."""
    declarations: list[dict[str, Any]] = []
    for schema in tool_schemas:
        decl: dict[str, Any] = {
            "name": schema["name"],
            "description": schema.get("description", ""),
        }
        params = schema.get("parameters")
        if isinstance(params, dict):
            props = params.get("properties")
            if isinstance(props, dict) and props:
                clean_params: dict[str, Any] = {
                    "type": params.get("type", "object"),
                    "properties": props,
                }
                req = params.get("required")
                if isinstance(req, list) and req:
                    clean_params["required"] = req
                decl["parameters"] = clean_params
        declarations.append(decl)
    return declarations


class GeminiLLMProvider(LLMProvider):
    """Standart urllib üzerinden Gemini Function Calling REST API'sine bağlanan sağlayıcı."""

    API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.5-flash",
        timeout: float = 15.0,
    ) -> None:
        resolved_key = os.environ.get("GEMINI_API_KEY", "") if api_key is None else api_key
        self._api_key: str = resolved_key.strip()
        self._model: str = model
        self._timeout: float = timeout

    def get_provider_name(self) -> str:
        return f"Gemini API ({self._model})"

    def is_configured(self) -> bool:
        """Geçerli bir API anahtarının tanımlı olup olmadığını döndürür."""
        return bool(self._api_key)

    def build_request_payload(
        self,
        user_message: str,
        home_summary: str,
        tool_schemas: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Gemini generateContent Function Calling isteği için JSON gövdesini hazırlar."""
        system_text = (
            "Sen bir akıllı ev otomasyon asistanısın. Kullanıcının doğal dildeki isteğini "
            "yalnızca sana verilen araç şemalarını (functionDeclarations) kullanarak yerine getir. "
            "Güvenlik PIN kodunu asla tahmin etme veya uydurma.\n"
            f"Güncel Ev Özeti: {home_summary}"
        )
        declarations = _sanitize_gemini_declarations(tool_schemas)
        return {
            "systemInstruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": user_message}]}],
            "tools": [{"functionDeclarations": declarations}],
        }

    def parse_api_response(self, raw_data: dict[str, Any]) -> LLMResponse:
        """Gemini API JSON yanıtındaki functionCall ve metin parçalarını LLMResponse'a çevirir."""
        tool_calls: list[ToolCall] = []
        text_parts: list[str] = []

        candidates = raw_data.get("candidates", [])
        if isinstance(candidates, list) and candidates and isinstance(candidates[0], dict):
            content = candidates[0].get("content")
            parts = content.get("parts", []) if isinstance(content, dict) else []
            if isinstance(parts, list):
                for part in parts:
                    if not isinstance(part, dict):
                        continue
                    func_call = part.get("functionCall")
                    if isinstance(func_call, dict) and func_call.get("name"):
                        args = func_call.get("args", {})
                        tool_calls.append(
                            ToolCall(
                                tool_name=str(func_call["name"]),
                                arguments=args if isinstance(args, dict) else {},
                            )
                        )
                    text = part.get("text")
                    if isinstance(text, str) and text.strip():
                        text_parts.append(text.strip())

        return LLMResponse(
            tool_calls=tool_calls,
            direct_reply="\n".join(text_parts),
            provider_name=self.get_provider_name(),
        )

    def plan_actions(
        self,
        user_message: str,
        home_summary: str,
        tool_schemas: list[dict[str, Any]],
    ) -> LLMResponse:
        if not self.is_configured():
            raise RuntimeError("GEMINI_API_KEY ortam değişkeni tanımlı değil.")

        url = f"{self.API_BASE_URL}/{self._model}:generateContent"
        payload = self.build_request_payload(user_message, home_summary, tool_schemas)
        encoded = json.dumps(payload).encode("utf-8")
        req = urllib_request.Request(
            url,
            data=encoded,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self._api_key,
            },
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=self._timeout) as resp:
                raw_data = json.loads(resp.read().decode("utf-8"))
        except (urllib_error.URLError, http_client.HTTPException, TimeoutError, ValueError) as err:
            raise RuntimeError(f"Gemini API bağlantısı başarısız oldu: {err}") from err

        return self.parse_api_response(raw_data)


class LocalRuleLLMProvider(LLMProvider):
    """Çevrimdışı demo ve test ortamı için deterministik yerel dil modeli sağlayıcısı."""

    def get_provider_name(self) -> str:
        return "Yerel Kural Tabanlı Sağlayıcı (Çevrimdışı)"

    def _detect_room(self, norm_clause: str, fallback_room: str = "Salon") -> str:
        if "yatak" in norm_clause:
            return "Yatak Odası"
        if "giris" in norm_clause or "koridor" in norm_clause:
            return "Giriş"
        if "salon" in norm_clause:
            return "Salon"
        return fallback_room

    def _parse_clause(self, clause: str, active_room: str) -> list[ToolCall]:
        calls: list[ToolCall] = []
        room_name = self._detect_room(clause, fallback_room=active_room)

        if "geri al" in clause or re.search(r"\bundo\b", clause):
            calls.append(ToolCall("undo_last_action"))

        if "eve gelis" in clause:
            calls.append(ToolCall("run_scenario", {"scenario_name": "Eve Geliş"}))
        elif "gece modu" in clause:
            calls.append(ToolCall("run_scenario", {"scenario_name": "Gece Modu"}))

        if "enerji rapor" in clause:
            calls.append(ToolCall("generate_energy_report"))
        if "guvenlik rapor" in clause or "denetim rapor" in clause:
            calls.append(ToolCall("generate_security_report"))
        if ("guc" in clause or "maliyet" in clause or "tuketim" in clause) and "rapor" not in clause:
            calls.append(ToolCall("get_power_summary"))

        if any(word in clause for word in ("isik", "lamba", "aydinlatma")):
            if re.search(r"\b(kapat\w*|sondur\w*)\b", clause):
                calls.append(ToolCall("set_room_lights", {"room_name": room_name, "turn_on": False}))
            elif re.search(r"\b(ac|acin|aciniz|yak|yakin|yakiniz)\b", clause):
                calls.append(ToolCall("set_room_lights", {"room_name": room_name, "turn_on": True}))

        temp_match = re.search(r"(-?\d+(?:[.,]\d+)?)\s*(?:derece|°\s*c\b|c\b)", clause)
        if temp_match:
            temp_val = float(temp_match.group(1).replace(",", "."))
            use_legacy_ac = "klima" in clause
            calls.append(
                ToolCall(
                    "set_room_temperature",
                    {
                        "room_name": room_name,
                        "temperature": temp_val,
                        "use_legacy_ac": use_legacy_ac,
                    },
                )
            )

        if ("guvenli" in clause or "alarm" in clause) and "rapor" not in clause:
            if "devre disi" in clause or re.search(r"\b(kapat\w*|sustur\w*)\b", clause):
                pin_match = re.search(r"(?:pin(?:\s*kodu)?[:\s]*(\d{4,})|(\d{4,})\s*pin)", clause)
                args: dict[str, Any] = {"target_mode": "Devre Dışı"}
                if pin_match:
                    args["pin"] = pin_match.group(1) or pin_match.group(2)
                calls.append(ToolCall("set_security_mode", args))
            elif "disarida" in clause:
                calls.append(ToolCall("set_security_mode", {"target_mode": "Dışarıda"}))
            elif "evde" in clause:
                calls.append(ToolCall("set_security_mode", {"target_mode": "Evde"}))

        return calls

    def plan_actions(
        self,
        user_message: str,
        home_summary: str,
        tool_schemas: list[dict[str, Any]],
    ) -> LLMResponse:
        _ = (home_summary, tool_schemas)
        norm = normalize_tr_text(user_message)
        clauses = [part.strip() for part in re.split(r"\bve\b|,(?!\d)|;", norm) if part.strip()]

        calls: list[ToolCall] = []
        active_room = "Salon"
        for clause in clauses:
            active_room = self._detect_room(clause, fallback_room=active_room)
            calls.extend(self._parse_clause(clause, active_room))

        if not calls:
            return LLMResponse(
                tool_calls=[],
                direct_reply=(
                    "Bu istek için uygun bir akıllı ev aracı eşleşmedi. Örnek: "
                    "'Salon ışıklarını aç ve sıcaklığı 23 derece yap', 'Eve Geliş senaryosunu çalıştır' "
                    "veya 'Enerji raporu çıkar'."
                ),
                provider_name=self.get_provider_name(),
            )

        return LLMResponse(tool_calls=calls, provider_name=self.get_provider_name())


def create_default_llm_provider() -> LLMProvider:
    """GEMINI_API_KEY tanımlıysa GeminiLLMProvider, değilse çevrimdışı yerel sağlayıcı döndürür."""
    gemini = GeminiLLMProvider()
    if gemini.is_configured():
        return gemini
    return LocalRuleLLMProvider()
