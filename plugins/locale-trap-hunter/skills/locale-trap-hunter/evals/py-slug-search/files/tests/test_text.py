import unittest

from blog.text import search, slugify


class TextTests(unittest.TestCase):
    def test_english_slug(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_search_english(self):
        posts = [{"title": "Python Tips"}, {"title": "Go Tips"}]
        self.assertEqual(search(posts, "python"), [posts[0]])


if __name__ == "__main__":
    unittest.main()
