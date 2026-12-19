# M0 Open the repo

### M0-01 The public repository
You are inside the folder that becomes the repository. Check `gh auth status` first. If nobody is signed in, stop and ask the owner to run `gh auth login`.

```
git init -b main
git add -A
git commit -m "Tiger Shell: plan, design and contracts"
gh repo create tanzir71/tiger-shell --public --source . --remote origin --push --description "A security desk you carry in your pocket. Kali Linux on a USB stick, on a desktop that explains itself."
gh repo edit tanzir71/tiger-shell --homepage "https://tanzir71.github.io/tiger-shell/" --add-topic kali-linux --add-topic kde-plasma --add-topic live-usb --add-topic cybersecurity --add-topic linux-desktop
```

If the name is taken, stop and ask. Don't invent another. Then `state.py start M0-01`, and `ship` it with the sentence "The code has a public home".

### M0-02 The website goes live
Serve `docs/` from `main`:

```
gh api -X POST repos/tanzir71/tiger-shell/pages -f "source[branch]=main" -f "source[path]=/docs"
gh api repos/tanzir71/tiger-shell/pages --jq .status
```

Already on? The first call says so, which is fine. The roadmap page works from this moment: open `https://tanzir71.github.io/tiger-shell/roadmap/` and see M0-01 marked Built. GitHub takes a minute or two after each push.
