# ReelChisel standing release rules

Emile requires the offline in-app guide to stay current. Every change to controls, workflows, defaults, shortcuts, agent tools, packaging or limitations must review and update the corresponding help, contextual hints, practice steps and affected screenshots or demonstrations in the same change. Check the actual UI against the text. Never defer documentation to a later release. Run help_smoke.py, ui_smoke.py, smoke.py, agent_smoke.py and narration_smoke.py before release. Test --check-narration --kokoro on the packaged executable when a local Kokoro environment is configured. Automated coverage cannot judge whether instructions or images are accurate.

Use VERSION as the single numeric major.minor.patch source. Start the integrated preview at 0.1.0. Increment it for subsequent releases, rebuild the installer and checksum, update download links and verify the installed title, guide and Windows version. Keep private demo recordings and user projects out of Git.

Run python release_checks.py after staging the installer. Verify that the public download matches the staged SHA-256 after pushing. Keep agent access opt-in.

For small app improvements and fixes, increment the last number (0.4.1 after 0.4.0, or 0.5.1 and 0.5.2 after 0.5.0). Reserve the middle number for larger feature releases and reset the last number to zero. Documentation and promotional changes alone do not change the app version.

## Tutorial production

Use [.agents/skills/reelchisel-lessons/SKILL.md](.agents/skills/reelchisel-lessons/SKILL.md) for every ReelChisel lesson. Show the finished result first with its intended sound. Fade into the explanation of how it was made. Check that transition in the final export before publishing.
