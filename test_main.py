import threading
import unittest
import urllib.request

from main import make_server


class ServesBoard(unittest.TestCase):
    def test_root_serves_whiteboard(self):
        server = make_server(0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            port = server.server_address[1]
            body = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode()
            self.assertIn('<canvas id="board"', body)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
