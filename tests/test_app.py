import unittest

from app import app
from services.recommendation_service import (
    compare_attribute_values,
    build_tfidf_matrix
)


class AppTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    # Головна сторінка
    def test_home_page(self):
        response = self.client.get("/")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)

    # Каталог товарів
    def test_catalog_page(self):
        response = self.client.get("/catalog")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)

    # Неіснуюча сторінка
    def test_page_not_found(self):
        response = self.client.get("/test-error")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 404)

    # Неіснуючий товар
    def test_product_not_found(self):
        response = self.client.get("/product/99999")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 404)

    # Офлайн-сторінка
    def test_offline_page(self):
        response = self.client.get("/offline")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)

    # Маніфест PWA
    def test_manifest(self):
        response = self.client.get("/static/manifest.json")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["display"],
            "standalone"
        )

    # Service Worker
    def test_service_worker(self):
        response = self.client.get("/service-worker.js")
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)


class RecommendationTests(unittest.TestCase):

    # Однакові числові характеристики
    def test_equal_numeric_attributes(self):
        result = compare_attribute_values(100, 100)
        self.assertEqual(result, 1.0)

    # Різні числові характеристики
    def test_different_numeric_attributes(self):
        result = compare_attribute_values(50, 100)
        self.assertEqual(result, 0.5)

    # Логічні характеристики
    def test_boolean_attributes(self):
        self.assertEqual(
            compare_attribute_values(True, True), 1.0
        )
        self.assertEqual(
            compare_attribute_values(True, False), 0.0
        )

    # Текстові характеристики
    def test_text_attributes(self):
        self.assertEqual(
            compare_attribute_values("Nylon", "nylon"), 1.0
        )
        self.assertEqual(
            compare_attribute_values("Nylon", "Cotton"), 0.0
        )

    # Формування матриці TF-IDF
    def test_tfidf_matrix(self):
        with app.app_context():
            products, vectorizer, matrix = build_tfidf_matrix()

            self.assertGreater(len(products), 0)
            self.assertIsNotNone(vectorizer)
            self.assertIsNotNone(matrix)
            self.assertEqual(matrix.shape[0], len(products))
            self.assertGreater(matrix.shape[1], 0)


if __name__ == "__main__":
    unittest.main()