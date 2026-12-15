Developing imio.secretfield
===========================

The package supports Plone 6.2 on Python 3.12, 3.13 and 3.14. It is a native
namespace package (PEP 420): ``src/imio`` has no ``__init__.py``.


Development buildout
--------------------

Create a virtualenv in the package::

    $ python3.12 -m venv venv

Install the requirements with pip::

    $ ./venv/bin/pip install -r requirements.txt

Run buildout::

    $ ./venv/bin/buildout

Start Plone in the foreground (http://localhost:8080, ``admin:admin``)::

    $ ./bin/instance fg

``buildout.cfg`` extends ``test_plone62.cfg``, which extends ``base.cfg``.


Running tests
-------------

With buildout::

    $ ./bin/test
    $ ./bin/test -t test_name
    $ ./bin/test-coverage

With tox, on the Python that runs tox::

    $ tox -e test

On one Python version, or on all of them::

    $ tox -e py314-plone62
    $ tox

List all tox environments::

    $ tox -l

Get a coverage report::

    $ tox -e coverage


Code style and checks
---------------------

Check the code style (pre-commit hooks), the declared dependencies and the
release files::

    $ tox -e lint
    $ tox -e dependencies
    $ tox -e release-check

Format the code::

    $ tox -e format


Tooling files
-------------

`plone.meta <https://github.com/plone/meta>`_ generates ``tox.ini``,
``pyproject.toml``, ``.pre-commit-config.yaml``, ``.flake8``,
``.editorconfig``, ``.gitignore`` and ``.gitlab-ci.yml``. Do not edit them:
change ``.meta.toml``, then generate them again::

    $ uvx --from=plone.meta config-package --branch current --no-commit .
