# ocr/categorizer.py

class ScreenshotCategorizer:

    def __init__(self):

        self.categories = {

            "Programming": [
                "python",
                "java",
                "javascript",
                "c++",
                "traceback",
                "exception",
                "error",
                "github",
                "git",
                "leetcode",
                "codeforces",
                "vscode",
                "visual studio",
                "terminal",
                "cmd",
                "pip",
                "import",
                "function",
                "class",
                "def",
                "return"
            ],

            "Assignment": [
                "assignment",
                "question",
                "semester",
                "marks",
                "exam",
                "quiz",
                "university",
                "college",
                "submission",
                "project"
            ],

            "Meeting": [
                "zoom",
                "google meet",
                "meet",
                "microsoft teams",
                "teams",
                "participants",
                "meeting"
            ],

            "Chat": [
                "whatsapp",
                "telegram",
                "discord",
                "messenger",
                "chat",
                "message"
            ],

            "Payment": [
                "invoice",
                "receipt",
                "payment",
                "upi",
                "credited",
                "debited",
                "transaction",
                "bank"
            ],

            "Shopping": [
                "amazon",
                "flipkart",
                "order",
                "cart",
                "buy now",
                "delivery"
            ],

            "Document": [
                "pdf",
                "document",
                "chapter",
                "page",
                "table",
                "figure"
            ]
        }

    def categorize(self, text):

        if not text:
            return "Uncategorized"

        text = text.lower()

        scores = {}

        for category, keywords in self.categories.items():

            score = 0

            for keyword in keywords:

                if keyword in text:
                    score += 1

            scores[category] = score

        best_category = max(scores, key=scores.get)

        if scores[best_category] == 0:
            return "General"

        return best_category