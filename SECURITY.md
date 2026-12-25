# Security

Mac on Blood is experimental. Blood is pre-alpha, and its cryptography and TLS have not been audited. Don't use
Mac on Blood to protect real secrets.

## Report a problem

Please don't describe a security problem in a public issue. Report it privately on GitHub:

1. Open the repository of the tool that has the problem.
2. Choose **Security**, then **Advisories**, then **Report a vulnerability**.

For this repository, or if you are not sure, use [this form](../../security/advisories/new).

Include the tool and its commit, the output of `blood --version`, your macOS version, the steps to repeat the problem, and
what an attacker could do. Never include real passwords, keys or personal data.

If the button is missing, open an issue that says only that you have a security report. Leave out all details.

## What is supported

Only the newest commit on `main` gets fixes. There is no promised response time.

- If the original tool has the same problem, report it to the original project too.
- Report problems in the Blood compiler or its libraries [to Blood](https://github.com/anomalyco/blood/security/advisories/new).
