"""A picture in a slide's picture box is cut to fill the box, never stretched (E10.27): what is cut off which side."""

from claudia_creates_io.picture_boxes import clip_of, cut_to_fill


def test_a_picture_wider_than_its_box_loses_its_sides_alike():
    # 4:1 into 2:1: half its width is shown, the middle
    assert cut_to_fill(400, 100, 200, 100) == (0.25, 0.0, 0.25, 0.0)


def test_a_picture_taller_than_its_box_loses_its_top_and_bottom_alike():
    # 1:4 into 1:1: a quarter of its height is shown, the middle
    assert cut_to_fill(100, 400, 50, 50) == (0.0, 0.375, 0.0, 0.375)


def test_a_picture_of_the_boxs_proportions_is_not_cut():
    assert cut_to_fill(300, 150, 200, 100) == (0.0, 0.0, 0.0, 0.0)


def test_a_picture_or_a_box_without_size_is_not_cut():
    assert cut_to_fill(0, 100, 200, 100) == (0.0, 0.0, 0.0, 0.0)
    assert cut_to_fill(100, 100, 200, 0) == (0.0, 0.0, 0.0, 0.0)


def test_the_clip_of_a_wide_picture_names_its_sides_in_odfs_order():
    # 192 × 96 px is 5.08 × 2.54 cm at 96 dpi; into a square box, a quarter of its width goes off each side
    assert clip_of(192, 96, 100, 100) == "rect(0cm, 1.27cm, 0cm, 1.27cm)"
