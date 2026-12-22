# Privacy fork of GuyKh/iec-custom-component

> **Archived (2026-12-22). Use upstream [GuyKh/iec-custom-component](https://github.com/GuyKh/iec-custom-component) instead.**
>
> A security review found these changes add little:
> - The login tokens, which must be stored anyway, almost certainly carry the ID number: IEC's Okta login uses `<ID>@iec.co.il` as the username, with the `profile` and `email` scopes.
> - The Masa host (`masaapi-wa.azurewebsites.net`) authenticates with IEC tokens and returns real account data, so it is IEC's backend (or something forwarding to it), not a third party.
> - The weekly update job ran upstream code in the same job as a token that can push to `main`, so it couldn't act as a review gate without more work.
>
> What protects the account is protecting the stored tokens: encrypted backups, few add-ons with file access, debug logging off.

`main` is upstream's `main` plus two commits, with upstream merged in from time to time:
1. **Privacy options** (`911dcc5`), written so upstream could take it as a pull request (defaults keep upstream's behaviour).
2. **Fork packaging**: this file, `hacs.json` and the name in `manifest.json`. Not for upstream.

## The privacy options

| Option | Default (as upstream) | When changed |
|---|---|---|
| **Remember my ID number** (login screen and Configure) | The ID number (ת"ז) is saved in the config entry and shown in its title | It's asked for only to log in and to log in again, and removed from the entry and its title |
| **Connection size** (Configure) | Read from `masaapi-wa.azurewebsites.net`, which isn't an `iec.co.il` host, sending it the login token | Set by hand as printed on the bill (`1X40`, `3X25`…), and that server is never called |

What is always saved: the login tokens (needed to keep logging in without a code) and the contract and BP numbers (needed to fetch data). The ID token from IEC's login may itself carry identity details.

`iec_api`'s client refuses to start without a valid ID, and uses it only to log in. Without a stored ID the integration gives it the placeholder `000000000`, which passes its checksum.

Also: the config flow no longer writes the login form (with the ID number) to the debug log.

## Install (HACS)

HACS → Custom repositories → `https://github.com/barakbk/iec-custom-component`, type Integration. `hacs.json` has no zip release, so HACS installs `main` and offers each new commit as an update. Then in the integration: untick **Remember my ID number** when adding it, and set the **Connection size** under **Configure**.

## Taking upstream changes

**Weekly, automatically:** `.github/workflows/upstream-update.yml` runs on Fridays at 12:00 Israel time (and by hand from the Actions tab). When upstream publishes a new **stable** release (betas are skipped), it merges the release into a branch, runs the tests, lint and the privacy checks, and opens a pull request into `main`:
- **"checks pass"**: read it, merge it. HACS then offers the update in Home Assistant.
- **"needs a look"**: the table says why: failing tests, new upstream code touching the ID number or the Azure lookup, or a new `iec-api` whose list of contacted hosts changed.
- **"merge conflict"**: merge locally (below), then close the pull request.

A pull request you close without merging isn't opened again for that release. Upstream's own workflows (release, automerge, tests…) are disabled in this fork, so only this one runs. GitHub pauses scheduled workflows in repos with no activity for 60 days; it emails first, and re-enabling is one click in the Actions tab.

Don't use GitHub's **Sync fork** button: it merges upstream's unreleased `main`, without the checks.

**Merge locally** (conflicts, or to take a release before Sunday):

```
git fetch upstream --tags
git merge <release tag>
python -m pytest tests
git push origin main
```

and the checks the workflow runs:
- `grep -rn "CONF_USER_ID" custom_components/iec --include=*.py`: any new read of the ID number must handle it being absent.
- `grep -rn "get_masa_connection_size\|get_masa_equipment\|get_masa_lookup" custom_components/iec`: any new call to the Azure host must also respect the manual connection size.
- A new `iec-api` version: read its changes before taking it.

Never rebase or force-push `main`: HACS follows it.

## Proposing it upstream

Commit 1 alone, on a branch from upstream's `main`: `git switch -c privacy-options upstream/main && git cherry-pick 911dcc5`, then push that branch and open the pull request from it.
