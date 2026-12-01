# First GitHub publication: `DrTol/dh-solph-dispatch-priority`

1. Confirm ownership and publication rights, including any employer obligations. Review the proposed MIT `LICENSE` and copyright holder before public release.
2. Run locally: `python -m pytest -q` and `python examples/run_dh_example.py`.
3. Open https://github.com/new, choose owner **DrTol**, name **dh-solph-dispatch-priority**, visibility **Private** initially, and leave GitHub README, license and .gitignore options unchecked (they are already included).
4. Unpack this distribution into a new local directory (not the older `solph_dispatch_priority` folder). In Anaconda Prompt from the new folder:

```bat
git init -b main
git add .
git status --short
git commit -m "Initial DH solph dispatch priority extension v0.3"
git remote add origin https://github.com/DrTol/dh-solph-dispatch-priority.git
git push -u origin main
```

5. Confirm README, sample data, examples, and the GitHub Actions tests are visible, and that no confidential or local data were uploaded.
6. Only after license/ownership review and CI checks, change visibility to Public if appropriate. This is a separate project, not a fork of oemof.solph.

If `git` is not recognized, install Git for Windows. If Git asks for identity, use `git config --global user.name "Your Git display name"` and `git config --global user.email "your-verified-address"` with your own preferred verified identity. GitHub may ask for browser authentication. Never put passwords or access tokens in repository files.
