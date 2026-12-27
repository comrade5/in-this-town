# Your job: the town square in `models\town\`

Read `..\CONSTRUCTION.md` (house bay system; its axes are y-up/+z front, yours z-up/-y front). Vertical film: houses are seen from the front at eye height, filling the picture behind the people, so fronts matter most and must look rich in close-up. Backs may be plain.

1. **house_a** (hero, in the middle of most shots): 5.0 wide, 3.2 deep, walls 4.6 high, roof ridge parallel to X with the tiled slope facing the viewer, eaves overhanging 0.35, ridge at about 7.0. Ochre plaster panels #E9B95C set back between dark timber beams (0.16 wide, two diagonal braces), stone base. Round-topped green door in the middle with steps, knocker and small lantern beside it; two storeys of casement windows (frame, cross bars, blue-grey glass `glass_window`, shutters in sage green with slats, flower boxes full of leaves and small round flowers in 4 colours). Roof: real individual terracotta tiles with rounded lower edge, overlapping rows, three slightly different tile materials mixed; ridge tiles; a brick chimney; one small dormer window.
2. **house_b**: 4.0 wide, steep gable facing the viewer, ridge at about 8.2, white-cream plaster with blue shutters, slate-blue tiles, a round attic window, a hanging shop sign with a teapot shape, striped awning over a shop window on the ground floor.
3. **house_c**: 4.2 wide, soft sage-green plaster, brown shingled roof with a gable, arched windows, small wooden balcony with flowers, a rose growing up one corner.
4. **bench**: 3.7 wide, seat top at z 0.52, seat from y -0.26 to 0.24, back rest at y 0.26 up to z 1.05 leaning back slightly; rounded wooden slats with a visible gap, dark cast-iron side frames with a curl and armrests at both ends (armrests outside |x| 1.80). Centre at the origin.
5. **tree**: 4.6 high, thick slightly curved trunk with roots and two boughs, crown of 7-9 smooth fused leaf puffs (`smooth_add` or `icosphere` with `deform("noise")`), three greens `leaf_a leaf_b leaf_c`, trunk free up to z 1.9.
6. **lamp**: street lamp 3.0 high, dark green cast iron, base with rings, lantern with four glass panes and a warm glowing bulb.
7. **bed**: raised flower bed, 3.0 wide, 0.8 deep, 0.35 high: rounded wooden sleepers, soil on top. No plants.
8. **bush**: 1.1 wide, 0.8 high, fused leaf puffs in two greens.
9. **stones**: eight separate parts `stone_1` ... `stone_8`, each centred at the origin (they will overlap in the preview, that is intended; build and check them side by side first, then move them back): cobblestones about 0.34 x 0.24 x 0.12 with well rounded, slightly domed tops and irregular outlines, one material `stone_cobble`.
10. **flag**: one triangular bunting flag 0.26 wide, 0.32 high, 0.012 thick, hanging down from the origin, material `cloth_flag`, soft edges.
