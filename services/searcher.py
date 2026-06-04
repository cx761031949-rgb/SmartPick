"""
浏览器搜索服务
"""
import webbrowser
import urllib.parse


class Searcher:
    """搜索引擎适配器"""

    ENGINES = {
        "google": "https://www.google.com/search?q={query}",
        "bing": "https://www.bing.com/search?q={query}",
        "baidu": "https://www.baidu.com/s?wd={query}",
        "github": "https://github.com/search?q={query}",
        "stackoverflow": "https://stackoverflow.com/search?q={query}",
        "mdn": "https://developer.mozilla.org/search?q={query}",
    }

    @staticmethod
    def search(text: str, engine: str = "google") -> bool:
        """
        在浏览器中搜索选中文本
        :param text: 搜索关键词
        :param engine: 搜索引擎标识
        :return: 是否成功打开浏览器
        """
        if not text.strip():
            return False

        encoded = urllib.parse.quote(text.strip())
        url_template = Searcher.ENGINES.get(engine, Searcher.ENGINES["google"])
        url = url_template.format(query=encoded)

        try:
            webbrowser.open(url, new=2)
            return True
        except Exception:
            return False
