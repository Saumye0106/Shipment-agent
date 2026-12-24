"""Packaging smoke tests (Task 11): verify entry-points compile and launcher files exist."""
import subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):

    def _compile(self, rel):
        r = subprocess.run(
            [sys.executable, '-m', 'py_compile', str(ROOT / rel)],
            capture_output=True,
        )
        self.assertEqual(r.returncode, 0,
                         f'{rel} does not compile:\n{r.stderr.decode()}')

    def test_server_compiles(self):
        self._compile('backend/server.py')

    def test_engine_compiles(self):
        self._compile('backend/engine.py')

    def test_tools_compiles(self):
        self._compile('backend/tools.py')

    def test_catalog_compiles(self):
        self._compile('backend/catalog.py')

    def test_seagraph_compiles(self):
        self._compile('backend/seagraph.py')

    def test_run_bat_exists(self):
        self.assertTrue((ROOT / 'run.bat').exists(), 'run.bat not found')

    def test_run_sh_exists(self):
        self.assertTrue((ROOT / 'run.sh').exists(), 'run.sh not found')

    def test_dockerfile_exists(self):
        self.assertTrue((ROOT / 'Dockerfile').exists(), 'Dockerfile not found')

    def test_run_bat_has_py_command(self):
        content = (ROOT / 'run.bat').read_text()
        self.assertIn('backend.server', content)

    def test_run_sh_has_python3_command(self):
        content = (ROOT / 'run.sh').read_text()
        self.assertIn('backend.server', content)

    def test_dockerfile_has_nonroot_user(self):
        content = (ROOT / 'Dockerfile').read_text()
        self.assertIn('USER app', content)

    def test_dockerfile_exposes_port(self):
        content = (ROOT / 'Dockerfile').read_text()
        self.assertIn('EXPOSE 8000', content)


if __name__ == '__main__':
    unittest.main()
