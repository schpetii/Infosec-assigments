# Information Security 2025/26

## Submission

You must mark your final submission by tagging it in git.
Use tags P1, P2, and P3, for assignment 1, assignment 2, end assignment 3, respectively.

To tag your submission and push the tag you can use:

```bash
git tag P1
git push --tags
```

If you wish to change your submission (before the deadline) you can use:

```bash
git tag -f P1
git push origin :refs/tags/P1
git push --tags -f
```

If you wish to entirely remove the tag you can use:

```bash
git push origin :refs/tags/P1
```

## Upstream

Add the upstream to your repository by using the following command:

```bash
git remote add upstream https://extgit.isec.tugraz.at/infosec/upstream.git
```

To pull updates from the upstream (e.g., if new assignments are released), use

```bash
git pull --no-rebase upstream main
```
