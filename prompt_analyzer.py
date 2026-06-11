import customtkinter as ctk
import threading
import json
import re

# ── 主題設定 ──────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── 四大要素顏色 ──────────────────────────────────────
COLORS = {
    "Task":    {"bg": "#1a3a6b", "fg": "#ffffff", "label": "Task 任務"},
    "Role":    {"bg": "#145214", "fg": "#ffffff", "label": "Role 角色"},
    "Format":  {"bg": "#b8860b", "fg": "#1a1a1a", "label": "Format 格式"},
    "Context": {"bg": "#3b0d6e", "fg": "#ffffff", "label": "Context 情境"},
    "Other":   {"bg": "#2b2b2b", "fg": "#cccccc", "label": "其他"},
}

SYSTEM_PROMPT = """你是一個提示詞分析專家。使用者會給你一段提示詞，你需要識別其中的四大要素：
- Task（任務）：明確的指令或要求，說明 AI 要做什麼
- Role（角色）：賦予 AI 的身份、專業或人設
- Format（格式）：輸出的格式、長度、結構要求
- Context（情境）：背景資訊、使用場景、限制條件

請以 JSON 格式回傳分析結果，格式如下：
{"segments": [{"text": "原文片段", "type": "Task|Role|Format|Context|Other"}, ...]}

規則：
1. 把整段提示詞切成若干片段，每個片段標上對應類型
2. 不屬於四大要素的文字標為 Other
3. 盡量保留原文，不要修改任何文字
4. 回傳純 JSON，不要加任何說明文字或 markdown 格式"""

GEMINI_MODEL = "gemini-2.5-flash"


def call_gemini(api_key: str, prompt: str) -> str:
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        raise Exception("請先執行：pip install google-genai")

    import time
    client = genai.Client(api_key=api_key)
    last_err = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=1000,
                ),
            )
            return response.text
        except Exception as e:
            last_err = e
            err_str = str(e)
            if "503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str:
                wait = (attempt + 1) * 3
                time.sleep(wait)
                continue
            raise

    raise Exception(f"Gemini 伺服器繁忙，請稍後再試。\n（已重試 3 次）\n{last_err}")


class PromptAnalyzerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("提示詞解析器")
        self.geometry("800x700")
        self.minsize(640, 560)
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # 標題列
        header = ctk.CTkFrame(self, corner_radius=0, fg_color="#0f1f3d")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="✦  提示詞解析器",
            font=ctk.CTkFont(size=20, weight="bold"), text_color="#e8f0fe"
        ).grid(row=0, column=0, sticky="w", padx=24, pady=14)
        ctk.CTkLabel(header,
            text="自動標記提示詞的四大要素：Task・Role・Format・Context　｜　Powered by Gemini 2.5 Flash",
            font=ctk.CTkFont(size=12), text_color="#8ab4f8"
        ).grid(row=1, column=0, sticky="w", padx=24, pady=(0, 12))

        # API Key 區
        cfg = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        cfg.grid(row=1, column=0, sticky="ew", padx=20, pady=(14, 0))
        cfg.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(cfg, text="Gemini\nAPI Key",
            font=ctk.CTkFont(size=13, weight="bold"), justify="center"
        ).grid(row=0, column=0, padx=(14, 8), pady=14)
        key_row = ctk.CTkFrame(cfg, fg_color="transparent")
        key_row.grid(row=0, column=1, sticky="ew", pady=14, padx=(0, 14))
        key_row.grid_columnconfigure(0, weight=1)
        self.key_entry = ctk.CTkEntry(key_row, show="•",
            font=ctk.CTkFont(size=13), height=38,
            placeholder_text="AQ. 或 AIza... 格式均可貼上")
        self.key_entry.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(key_row, text="👁", width=42, height=38,
            fg_color="#2b2b2b", hover_color="#3a3a3a",
            command=self._toggle_key
        ).grid(row=0, column=1, padx=(6, 0))
        ctk.CTkLabel(key_row,
            text="免費申請：https://aistudio.google.com/apikey",
            font=ctk.CTkFont(size=11), text_color="#8ab4f8"
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # 主體
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=20, pady=14)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(body, text="貼上你的提示詞",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.input_box = ctk.CTkTextbox(body, font=ctk.CTkFont(size=14),
            corner_radius=8, border_width=1, border_color="#3a3a3a",
            wrap="word", height=160)
        self.input_box.grid(row=1, column=0, sticky="nsew")

        # 按鈕列
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", pady=10)
        self.analyze_btn = ctk.CTkButton(btn_row, text="  分析  ",
            font=ctk.CTkFont(size=14, weight="bold"), height=40,
            corner_radius=8, fg_color="#1a3a6b", hover_color="#2a5298",
            command=self._start_analysis)
        self.analyze_btn.pack(side="left")
        ctk.CTkButton(btn_row, text="清除", font=ctk.CTkFont(size=13),
            height=40, width=80, corner_radius=8,
            fg_color="#2b2b2b", hover_color="#3a3a3a",
            command=self._clear_all).pack(side="left", padx=(8, 0))
        self.status_label = ctk.CTkLabel(btn_row, text="",
            font=ctk.CTkFont(size=12), text_color="#8ab4f8")
        self.status_label.pack(side="left", padx=(12, 0))

        # 圖例 & 結果
        self.legend_frame = ctk.CTkFrame(body, fg_color="transparent")
        self.legend_frame.grid(row=3, column=0, sticky="ew", pady=(0, 6))
        ctk.CTkLabel(body, text="分析結果",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=4, column=0, sticky="w", pady=(0, 6))
        self.result_box = ctk.CTkTextbox(body, font=ctk.CTkFont(size=14),
            corner_radius=8, border_width=1, border_color="#3a3a3a",
            wrap="word", state="disabled", height=200)
        self.result_box.grid(row=5, column=0, sticky="nsew")
        body.grid_rowconfigure(5, weight=1)

    def _toggle_key(self):
        self.key_entry.configure(
            show="" if self.key_entry.cget("show") == "•" else "•")

    def _clear_all(self):
        self.input_box.delete("1.0", "end")
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", "end")
        self.result_box.configure(state="disabled")
        for w in self.legend_frame.winfo_children():
            w.destroy()
        self.status_label.configure(text="")

    def _set_status(self, msg, color="#8ab4f8"):
        self.status_label.configure(text=msg, text_color=color)

    def _start_analysis(self):
        prompt = self.input_box.get("1.0", "end").strip()
        api_key = self.key_entry.get().strip()
        if not api_key:
            self._set_status("⚠ 請先填入 Gemini API Key", "#f28b82"); return
        if not prompt:
            self._set_status("⚠ 請先輸入提示詞", "#f28b82"); return
        self.analyze_btn.configure(state="disabled", text="分析中…")
        self._set_status("⏳ Gemini 2.5 Flash 正在解析…", "#8ab4f8")
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", "end")
        self.result_box.configure(state="disabled")
        for w in self.legend_frame.winfo_children():
            w.destroy()
        threading.Thread(target=self._worker, args=(api_key, prompt, 0), daemon=True).start()

    def _worker(self, api_key, prompt, attempt):
        if attempt > 0:
            self.after(0, self._set_status, f"⏳ 伺服器繁忙，第 {attempt} 次重試中…", "#f8a95a")
        try:
            raw = call_gemini(api_key, prompt)
            clean = re.sub(r"```json|```", "", raw).strip()
            parsed = json.loads(clean)
            self.after(0, self._render, parsed["segments"])
        except json.JSONDecodeError:
            self.after(0, self._show_error, "AI 回傳格式異常，請再試一次")
        except Exception as e:
            self.after(0, self._show_error, str(e))

    def _render(self, segments):
        self.analyze_btn.configure(state="normal", text="  分析  ")
        self._set_status("✓ 分析完成", "#81c995")
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", "end")
        for key, c in COLORS.items():
            self.result_box.tag_config(key, background=c["bg"], foreground=c["fg"])
        used = []
        for seg in segments:
            t = seg.get("type", "Other")
            if t not in COLORS:
                t = "Other"
            self.result_box.insert("end", seg["text"], t)
            if t != "Other" and t not in used:
                used.append(t)
        self.result_box.configure(state="disabled")
        for key in used:
            c = COLORS[key]
            ctk.CTkLabel(self.legend_frame, text=f"  {c['label']}  ",
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=c["bg"], text_color=c["fg"], corner_radius=6,
            ).pack(side="left", padx=(0, 6), pady=4)

    def _show_error(self, msg):
        self.analyze_btn.configure(state="normal", text="  分析  ")
        self._set_status(f"✗ {msg}", "#f28b82")


if __name__ == "__main__":
    app = PromptAnalyzerApp()
    app.mainloop()