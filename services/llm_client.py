"""
大模型 API 客户端 — 兼容 OpenAI / DeepSeek / 通义千问 等格式
支持自定义 base_url、多模型、流式输出
"""
import json
import threading
from typing import Callable, Dict, Generator, Optional
import requests

from config import config


class LLMClient:
    """多模型兼容的 LLM 客户端（OpenAI 协议）"""

    # 代码解释：三档详细程度
    EXPLAIN_PROMPTS = {
        "simple": (
            "你是一名资深程序员助手。请用简洁的语言解释以下代码的整体功能和关键逻辑。"
            "控制在 200 字以内，突出核心要点即可。"
        ),
        "standard": (
            "你是一名资深程序员助手。请解释以下代码，格式如下：\n"
            "1. 整体功能：一句话概括\n"
            "2. 关键逻辑：逐段说明核心步骤\n"
            "3. 注意事项：指出潜在问题或改进建议"
        ),
        "detailed": (
            "你是一名资深程序员导师。请对以下代码进行逐行逐词地详细解释，格式如下：\n\n"
            "## 整体功能\n"
            "先说这段代码的整体目标（一句话概括）。\n\n"
            "## 逐行解释\n"
            "对每一行代码按以下格式解释：\n\n"
            "`原始代码行`\n"
            "- 逐词拆解：列出该行中每个关键字/命令/参数，逐一解释其含义和作用\n"
            "- 整体作用：说明这行代码做了什么\n\n"
            "例如对于 `New-Item -ItemType Directory -Force -Path $dataDir`：\n"
            "- `New-Item`：PowerShell 创建新项目（文件/目录）的 cmdlet\n"
            "- `-ItemType Directory`：指定创建类型为目录（文件夹）\n"
            "- `-Force`：强制执行，即使同名目录已存在也不报错\n"
            "- `-Path $dataDir`：在变量 $dataDir 指定的路径创建\n"
            "- 整体作用：在 $dataDir 路径强制创建一个目录\n\n"
            "## 注意事项\n"
            "指出代码中可能的问题、改进建议、适用场景等。\n\n"
            "请严格按照以上格式输出，不要省略。"
        ),
    }

    # 预定义系统提示词
    SYSTEM_PROMPTS = {
        "explain": "",  # 运行时根据配置选择
        "translate": (
            "你是一名专业翻译。请将以下文本翻译，只输出译文，不要添加任何解释或额外内容。"
        ),
        "polish": (
            "你是一名资深文字编辑。请润色以下文本：修正语法错误、使表达更流畅自然、"
            "保持原意不变。只输出润色后的文本，不要添加解释。"
        ),
        "test": "Hello, respond with just 'OK'.",
    }

    def __init__(self):
        self._last_usage: Optional[dict] = None  # 最近一次调用的 token 统计
        self._refresh_config()

    @property
    def last_usage(self) -> Optional[dict]:
        """最近一次 API 调用的 token 使用情况 {prompt_tokens, completion_tokens, total_tokens}"""
        return self._last_usage

    def _refresh_config(self):
        """每次调用前刷新配置（支持热更新）"""
        self._api_key = config.get("api.api_key", "")
        self._base_url = config.get("api.base_url", "https://api.openai.com/v1")
        self._model = config.get("api.model", "gpt-3.5-turbo")
        self._max_tokens = int(config.get("api.max_tokens", 2000))
        self._temperature = float(config.get("api.temperature", 0.7))
        self._timeout = int(config.get("api.timeout", 30))

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

    def _build_chat_url(self) -> str:
        """构建 API 端点 URL，兼容各种 base_url 格式"""
        base = self._base_url.rstrip("/")
        # 如果用户已经写了完整路径
        if base.endswith("/chat/completions"):
            return base
        # 如果用户写了 /v1 但没写 chat/completions
        if "/v1" in base and not base.endswith("/chat/completions"):
            return f"{base}/chat/completions"
        # 默认拼接
        return f"{base}/chat/completions"

    def chat(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        action: str = "explain",
        on_chunk: Optional[Callable[[str], None]] = None,
    ) -> str:
        """
        发送对话请求
        :param user_message: 用户消息
        :param system_prompt: 自定义系统提示词
        :param action: 操作类型（用于获取预设提示词）
        :param on_chunk: 流式输出回调（每段文本）
        :return: 模型回复文本
        """
        self._refresh_config()  # 每次调用前刷新配置
        if system_prompt is None:
            # 代码解释根据配置选择档位
            if action == "explain":
                level = config.get("api.explain_level", "detailed")
                system_prompt = self.EXPLAIN_PROMPTS.get(level, self.EXPLAIN_PROMPTS["detailed"])
            else:
                system_prompt = self.SYSTEM_PROMPTS.get(action, self.EXPLAIN_PROMPTS["standard"])

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        if on_chunk:
            return self._stream_chat(messages, on_chunk)
        return self._sync_chat(messages)

    def _sync_chat(self, messages: list) -> str:
        """同步调用（非流式）"""
        url = self._build_chat_url()
        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._max_tokens,
            "temperature": self._temperature,
            "stream": False,
        }
        # 调试日志
        masked_key = (self._api_key[:8] + "***") if len(self._api_key) > 8 else "(empty)"
        print(f"[LLM] 请求 URL: {url}", flush=True)
        print(f"[LLM] 模型: {self._model}, Key: {masked_key}, 超时: {self._timeout}s", flush=True)

        try:
            resp = requests.post(
                url, headers=self._get_headers(),
                json=payload, timeout=self._timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            # 提取 token 使用量
            usage = data.get("usage", {})
            self._last_usage = {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            }
            return data["choices"][0]["message"]["content"].strip()
        except requests.exceptions.Timeout as e:
            print(f"[LLM] 超时: {e}", flush=True)
            return "请求超时，请检查网络或在设置中增加超时时间"
        except requests.exceptions.ConnectionError as e:
            import traceback
            print(f"[LLM] 连接错误: {e}", flush=True)
            print(traceback.format_exc(), flush=True)
            return (
                f"无法连接 API 服务器 (URL: {url})\n"
                f"错误详情: {e}\n\n"
                "请检查:\n"
                "1. Base URL 是否正确\n"
                "2. 网络连接是否正常\n"
                "3. 是否需要代理"
            )
        except requests.exceptions.HTTPError as e:
            code = e.response.status_code if e.response is not None else "?"
            detail = ""
            if e.response is not None:
                try:
                    detail = str(e.response.json())
                except Exception:
                    detail = e.response.text[:300] if e.response.text else ""
            print(f"[LLM] HTTP {code}: {detail}", flush=True)
            if code == 401:
                return "API 密钥无效，请在设置中配置正确的 API Key"
            if code == 429:
                return "API 请求频率过高，请稍后重试"
            if code == 404:
                return (
                    f"模型 '{self._model}' 不存在或 API 端点错误。\n"
                    "请检查 Base URL 和模型名称。"
                )
            return f"API 错误 [{code}]: {detail[:300]}"
        except Exception as e:
            import traceback
            print(f"[LLM] 未知错误: {e}", flush=True)
            print(traceback.format_exc(), flush=True)
            return f"请求异常: {str(e)}"

    def _stream_chat(self, messages: list, on_chunk: Callable[[str], None]) -> str:
        """流式调用"""
        url = self._build_chat_url()
        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._max_tokens,
            "temperature": self._temperature,
            "stream": True,
        }
        full_text = []
        try:
            resp = requests.post(
                url, headers=self._get_headers(),
                json=payload, timeout=self._timeout, stream=True,
            )
            resp.raise_for_status()
            for line in resp.iter_lines(decode_unicode=True):
                if not line or line.startswith(":"):
                    continue
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            full_text.append(content)
                            on_chunk(content)
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
            return "".join(full_text).strip()
        except requests.exceptions.Timeout:
            error_msg = f"请求超时 ({self._timeout}s)，请在设置中增加超时时间或检查模型名称"
        except requests.exceptions.ConnectionError:
            error_msg = f"无法连接 {self._base_url}，请检查 Base URL 和网络"
        except requests.exceptions.HTTPError as e:
            code = e.response.status_code if e.response is not None else "?"
            if code == 401:
                error_msg = "API Key 无效，请检查密钥"
            elif code == 404:
                error_msg = f"模型 '{self._model}' 不存在，请检查模型名称"
            else:
                error_msg = f"API 错误 [{code}]"
        except Exception as e:
            error_msg = f"流式请求失败: {str(e)}"

        on_chunk(error_msg)
        return error_msg

    def chat_async(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        action: str = "explain",
        callback: Optional[Callable[[str], None]] = None,
    ):
        """
        异步调用（后台线程）
        :param callback: 完成后回调，参数为完整回复文本
        """
        def _run():
            result = self.chat(user_message, system_prompt, action)
            if callback:
                callback(result)

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return t

    def check_api_key(self) -> bool:
        """检查 API 密钥是否已配置"""
        key = config.get("api.api_key", "")
        return bool(key and len(key) > 10)

    def test_connection_async(self, callback: Callable[[str], None]):
        """
        异步测试 API 连接（在后台线程运行，完成后回调）
        """
        def _run():
            try:
                result = self.chat("Hi", action="test")
                if "OK" in result:
                    callback("连接成功！API 响应正常。")
                elif "ConnectionError" in result or "无法连接" in result:
                    callback("连接失败：无法访问 API 服务器")
                elif "401" in result or "密钥无效" in result:
                    callback("API Key 无效")
                elif "404" in result or "不存在" in result:
                    callback(f"模型 '{config.get('api.model')}' 不存在")
                else:
                    callback(f"API 已响应，但返回异常: {result[:200]}")
            except Exception as e:
                callback(f"连接失败: {str(e)}")

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return t
