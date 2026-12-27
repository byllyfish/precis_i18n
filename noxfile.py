"""Run the upstream test suite locally with Nox."""

import shutil
import tempfile
from pathlib import Path

import nox


PYTHONS = ('3.10', '3.11', '3.12', '3.13', '3.14', '3.15', 'pypy3.10', 'pypy3.11')
ROOT = Path(__file__).resolve().parent
UNICODEDATA2 = {
    '3.10': '15.0.0',
    '3.11': '15.1.0',
    '3.12': '16.0.0',
    '3.13': '17.0.1',
}

nox.options.sessions = ['tests']
nox.options.error_on_missing_interpreters = True


def _test(session):
    session.chdir(str(ROOT))
    session.run('python', '-m', 'unittest', *(session.posargs or ['discover']))


@nox.session(python=PYTHONS)
def tests(session):
    """Run the source suite with Python's native Unicode data."""
    _test(session)


@nox.session(python=PYTHONS)
def alternate(session):
    """Run the source suite with the alternate Unicode versions used by CI."""
    version = UNICODEDATA2.get(session.python, '18.0.0')
    session.install(f'unicodedata2=={version}')
    _test(session)


@nox.session(python=PYTHONS)
def installed(session):
    """Run the upstream tests against the isolated installed distribution."""
    session.install('--no-deps', str(ROOT))
    with tempfile.TemporaryDirectory(dir=session.create_tmp()) as directory, session.chdir(directory):
        shutil.copytree(ROOT / 'test', 'test', ignore=shutil.ignore_patterns('__pycache__'))
        session.run(
            'python', '-I', '-c',
            'import precis_i18n, sys, sysconfig, unittest; from pathlib import Path; '
            'assert Path(sysconfig.get_path("purelib")) in Path(precis_i18n.__file__).parents; '
            'sys.path.insert(0, str(Path.cwd())); unittest.main(module=None)',
            *(session.posargs or ['discover']),
        )


@nox.session(python='3.13')
def checks(session):
    """Run README examples, syntax checks and the public type checks."""
    session.install('flake8==7.3.0', 'mypy==1.20.2', 'unicodedata2==15.1.0')
    session.chdir(str(ROOT))
    session.run('python', '-m', 'doctest', 'README.md')
    session.run('flake8', 'precis_i18n', 'test', 'tools', 'noxfile.py', '--select=E9,F63,F7,F82')
    session.run('mypy', '--strict', 'precis_i18n')
