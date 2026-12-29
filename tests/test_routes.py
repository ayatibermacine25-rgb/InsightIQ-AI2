import unittest
from app import app


class TestFlaskRoutes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()

    def test_dashboard(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_module_routes(self):
        routes = [
            "/analyzer",
            "/pdf",
            "/website",
            "/comparison",
            "/company",
            "/seo",
            "/competitors",
            "/research",
            "/assistant",
            "/reports",
        ]

        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)

    def test_health_route(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

    def test_nonexistent_route(self):
        response = self.client.get("/this-page-does-not-exist")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
