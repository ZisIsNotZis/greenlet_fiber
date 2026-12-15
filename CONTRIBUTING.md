# Contributing

Use [Issues](https://github.com/ZisIsNotZis/greenlet_fiber/issues) for questions and reproducible bugs. Include Python, greenlet and OS versions, a minimal example, the expected event order and the actual handle states. Remove secrets. For sensitive reports see [SECURITY.md](SECURITY.md).

In an activated virtual environment from the checkout:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
python -m greenlet_fiber.example
```

Open a pull request against main. Describe the behavior change and add a regression test using the public imports. Assert event order and handle termination. Avoid sleep-based timing tests. Run cyclic waits in a disposable thread because a blocked cycle survives a failed drain. Update the README and changelog for API changes. CI builds a wheel through the source distribution and tests the installed package in isolated Python mode.
