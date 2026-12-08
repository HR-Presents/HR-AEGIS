
import unittest

from agents.research.official_sources import official_search


class OfficialSourceTests(unittest.TestCase):

    def test_python_documentation(self):
        urls = official_search("How Python functions return values")
        self.assertTrue(urls)
        self.assertTrue(all(
            url.startswith("https://docs.python.org/")
            for url in urls
        ))

    def test_docker_documentation(self):
        urls = official_search("Docker containers")
        self.assertTrue(any(
            "docs.docker.com" in url for url in urls
        ))

    def test_virtualization_documentation(self):
        urls = official_search("Docker and virtual machines")
        self.assertTrue(any(
            "learn.microsoft.com" in url for url in urls
        ))

    def test_unknown_topic(self):
        self.assertEqual(
            official_search("Ancient Roman history"), []
        )

    def test_word_boundary(self):
        self.assertEqual(
            official_search("pythonic"), []
        )

    def test_bounded_results(self):
        self.assertLessEqual(
            len(official_search(
                "Python Docker Kubernetes Git Linux"
            )),
            4,
        )
