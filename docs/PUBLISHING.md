# Publish on GitHub (first release)

The archive is intended for a public repository named `euro-expense-tracker` under `alizangeneh`. Public standard GitHub-hosted runners are normally free; limits and GitHub policies may change. No paid signing service, PAT, or external release secret is configured. The workflow uses GitHub's built-in token. You must own or have write access to the repository.

## 1. Create a repository

Visit https://github.com/new, choose `alizangeneh` and `euro-expense-tracker`, select **Public**, and create an empty repository. Do not initialize a README, license or gitignore, because the project already includes those. If the repository exists with work in it, clone it and reconcile changes rather than overwriting history.

## 2. Push the full project

Extract the source ZIP. Open a terminal in the `euro-expense-tracker` folder (the folder containing README.md and `.github`). Git must be installed and authenticated (for HTTPS use Git Credential Manager, GitHub CLI, or a token with workflow permissions, not your GitHub password).

```bash
git init -b main
git add .
git status --short
git commit -m "Initial release of Euro Expense Tracker"
git remote add origin https://github.com/alizangeneh/euro-expense-tracker.git
git push -u origin main
```

If Git requests your identity, configure `git config user.name "Ali Zangeneh"` and `git config user.email "YOUR_GITHUB_EMAIL"` (or your GitHub no-reply address), then retry the commit. Ensure `.github/workflows/build-release.yml` is included, and `expenses.csv` is not. Using Git rather than a browser upload helps preserve hidden folders and file permissions.

## 3. Check GitHub Actions

In the repository, open **Actions > Build, test and release** and check the run triggered by the main push. If workflows are disabled, enable them in repository Settings > Actions > General. Confirm all four matrix jobs pass. Branch builds only create Actions artifacts; they do not publish a public release. You can manually run the workflow from Actions for another test.

## 4. Publish version 1.0.0

The provided `VERSION` is `1.0.0`. After the main build succeeds:

```bash
git tag -a v1.0.0 -m "Euro Expense Tracker v1.0.0"
git push origin v1.0.0
```

The tag starts a fresh four-platform build. GitHub Actions publishes the four archives and SHA256SUMS.txt only if every build and the asset validation succeeds. Do not create a release manually beforehand; the release job uses `gh release create --verify-tag` and will fail if the release already exists. The built-in GitHub token must be allowed to create releases under repository/organization policy; the workflow requests `contents: write` for that job.

Open https://github.com/alizangeneh/euro-expense-tracker/releases after success. GitHub also supplies source archives automatically. Download and manually test the platform assets on real target computers if possible.

## Future versions

Change `VERSION` and `CHANGELOG.md`, commit, push main, confirm the build, create and push a matching new tag (e.g. `v1.0.1`). A tag/version mismatch fails the workflow. Never move a publicly released version tag to new code; publish a new patch instead.

## Troubleshooting

- Missing workflow: confirm the hidden `.github/workflows` directory is committed, Actions is enabled, and your default branch is `main`.
- Build failure: open the failed job's logs. Fix in source and push; use a new version/tag if necessary. A failed platform prevents the release job from running.
- Release permission failure: check Actions repository policy, tag restrictions, and write permissions. No personal token is required for normal publishing.
- Existing release: inspect it and its assets before retrying; the workflow intentionally avoids overwriting existing releases. Publish a new version when appropriate.
- OS security prompts: see INSTALL.md. This free release does not provide paid Windows code signing or Apple notarization.
