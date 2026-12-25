"""Analytics feedback foundation."""


class AnalyticsEngine:
    def score_content(self, views=0, retention=0):
        return {
            "views": views,
            "retention": retention,
            "score": (views * 0.5) + (retention * 0.5)
        }
