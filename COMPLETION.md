# Package verification · 2026-12-15

The root package is the cooperative implementation. [README](README.md) defines its API. [Dashboard](dashboard.html) summarizes this snapshot. Update both records when the acceptance evidence changes.

## Reproduce the installed check

From the repository root with uv and Python 3.12, using a fresh temporary directory in Bash:

```bash
work=$(mktemp -d)
uv build --python 3.12 -o "$work/out"
uv venv --python 3.12 "$work/check"
py="$work/check/bin/python"
uv pip install --python "$py" "$work"/out/*.whl
"$py" -I -c 'import greenlet_fiber as g; print(g.__file__, g.__all__)'
"$py" -I -m unittest discover -s tests -v
"$py" -I -m greenlet_fiber.example
```

Local WSL run with cached dependencies, CPython 3.12.16 and greenlet 3.5.6. Source and installed wheel passed 14 tests and the example. The example checks a live dependency across a yield, a failure delivered to the caller and a second drain ending with all five handles dead. The wheel contains only the package initializer, cooperative implementation, runnable example and distribution metadata including the MIT license.

## Why this design

The prior diagnostics recorded a queue empty while a handle was still alive and a wait returning early. The [original implementation](https://github.com/ZisIsNotZis/greenlet_fiber/tree/a72519a4b0cde50f63b0339632fce166ffdbbed6) is excluded from the build.

A task always transfers back to its thread root. Only the root observes termination after switch returns and removes that dependency from waiting sets. A yielded task stays live. Root wait keeps its own pending set so it can stop without running just-awakened consumers. The shared-target regression checks that boundary. No throughput guarantee follows from these functional checks.

See [GitHub Actions](https://github.com/ZisIsNotZis/greenlet_fiber/actions) for Linux matrix results. Native Windows and preemption are outside this verification. Distribution is via GitHub Releases.

## Public v0.1.0 check

[Release](https://github.com/ZisIsNotZis/greenlet_fiber/releases/tag/v0.1.0) at `63016d6` passed [Linux CI on Python 3.12, 3.13 and 3.14](https://github.com/ZisIsNotZis/greenlet_fiber/actions/runs/49538840609). Both downloaded assets matched the local build and SHA256SUMS. A fresh Python 3.12 environment outside the checkout installed the public wheel via the README URL. The example ended with `all handles terminated` twice, the README snippet printed the documented order, pip reported no broken requirements and all 14 tests from the downloaded source archive passed against the installed package.
