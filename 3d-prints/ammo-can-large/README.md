# Ammo can, large (about 10 x 8 in)

The same design as `../ammo-can/`, sized up to the biggest box that prints in one piece on the P2S
(256 mm bed). Generated with:

    python3 ../ammo-can/ammo_box.py --length 250 --width 203 --height 180 \
        --text1-size 24 --text2-size 13 --lid-text-size 28 --out .

**Outside:** 9.94 x 8.68 x 8.11 in (252 x 220 x 206 mm) assembled. Body prints at 252 x 215 x 180 mm,
lid at 250 x 220 x 41 mm. Both fit the P2S bed. See `ammo_can_large_dimensions.pdf`.

Parts, print orientation, settings and assembly are the same as the small can (see `../ammo-can/README.md`).
Checks in `report.json`: all parts closed solids; no lid/body overlap from closed to 120 degrees open;
handle swings 0 to 180 degrees clear.
