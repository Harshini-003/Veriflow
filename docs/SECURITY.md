# Security

Threats include unauthorized privilege assignment, cross-account record access, bulk CSV resource abuse, accidental secret exposure, unsafe model loading and misleading interpretation of model scores. Public registration defaults to Risk Analyst. Demo login requires the explicit demo environment and creates an isolated analyst. Operators explicitly provision an Admin. Backend authorization protects ownership and global controls. Production requires its own signing key and MySQL configuration.

JWT bearer tokens are readable by the current browser origin's JavaScript. Rate limits are process-local. Trusted serialized model storage must be isolated from upload paths. Case notes are sensitive and are omitted from the general audit listing. This portfolio application has no regulatory or banking certification. See the delivery report for verification scope.

The installed direct-dependency audit flagged python-jose 3.5.0 with no upstream fix. JWT verification is restricted to HS256 and uses a private symmetric secret supplied by the operator. The application has no asymmetric JWT verification configuration. The advisory remains open at dependency level. [GitHub advisory GHSA-3qf3-8w2g-rqmx](https://github.com/advisories/GHSA-3qf3-8w2g-rqmx)
