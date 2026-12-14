# Review mock-ups (groups 2–4)

The scripts that drew the pictures on the review page "Runes global theme – review" (title bars, buttons, frames,
app controls, pointers, boot menu, boot splash, login, lock screen, splash after login). They are the visual
reference for the KDE-Themery generator parts – not used by any build.

- `winmock.py` – shared helpers (granite, palette colours, title bars t1/t2/t3, buttons b1/b2/b3 + lit b2l/b3l)
- `g2b.py` – frames + shadows (f1/f2/f3), app controls (c1/c2/c3)
- `cursmock.py` – pointers (k1 clean, k2 carved stone, k3 glowing rune; busy ring of clean runes)
- `g4mock.py`, `g4v2.py` – group 4: boot menu (GRUB), boot splash (Plymouth), login (SDDM), lock screen, splash after login;
  `g4v2.py` is the final round: gold for the pre-login parts, two backgrounds (richer granite pattern / blurred standing stones)

They expect the old workspace layout (`T` = path of this repo's `packs/runes`, output folder `out/`); adjust the paths at the top to run them.
