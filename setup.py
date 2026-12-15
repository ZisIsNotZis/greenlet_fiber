from pathlib import Path

from setuptools import setup

url = 'https://github.com/ZisIsNotZis/greenlet_fiber'

setup(
    name='greenlet_fiber',
    version='0.1.0',
    packages=['greenlet_fiber'],
    python_requires='>=3.12',
    install_requires=['greenlet'],
    author='ZisIsNotZis',
    license='MIT',
    description='Cooperative FIFO scheduling and termination waits for Python greenlets',
    long_description=Path('README.md').read_text(encoding='utf-8').replace(
        '](docs/', f']({url}/raw/main/docs/'),
    long_description_content_type='text/markdown',
    url=url,
    project_urls={'Issues': f'{url}/issues', 'Changelog': f'{url}/blob/main/CHANGELOG.md'},
)
