# Security reports

Please keep vulnerabilities out of public issues. [Report privately to the maintainer](https://github.com/ZisIsNotZis/greenlet_fiber/security/advisories/new). Include affected versions, impact and minimal reproduction steps without credentials or sensitive data.

Only run trusted callables. Fibers share Python process state. Direct greenlet switching and mutation of handles bypass the scheduler's guarantees.
