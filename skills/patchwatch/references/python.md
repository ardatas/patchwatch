# Python applications and tools

Inventory interpreters, virtual environments, package indexes, build backends, extras, markers, constraints, requirements includes, lockfiles, native wheels and system libraries. Inspect imports in standalone scripts for undeclared tools. Record the version as unknown until supported by environment metadata. Distinguish build-only tooling from the application environment.

Check the [Python lifecycle](https://devguide.python.org/versions/), [security notices](https://www.python.org/news/security/), [PyPI](https://pypi.org/) release histories and upstream advisories. Compare normalized names and PEP 440 versions with markers evaluated for the target platform. Check yanked files and distribution backports. Avoid querying private indexes through a public fallback.

For Django check its [security releases](https://www.djangoproject.com/weblog/) and support line. For FastAPI include Starlette, Pydantic, multipart parsers and ASGI servers. For Flask include Werkzeug, Jinja and extensions. Check background queues and scheduled jobs separately from web processes.

Use the established lock generator and preserve hashes. Test in an isolated environment matching the deployed interpreter. Run dependency consistency checks, imports and relevant request, serialization, file handling and worker tests. Review any new source build, changed native dependency or incompatible Python floor manually.
