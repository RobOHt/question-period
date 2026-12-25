import math

import pytest
from PIL import Image

from qp.claude import ClaudeError, arrived, picture, text, weight


@pytest.fixture
def sheet(tmp_path):
    path = tmp_path / "a.png"
    Image.new("L", (2295, 1622), 255).save(path)
    return picture(path)


def test_a_picture_weighs_what_it_costs(sheet, tmp_path):
    assert weight([sheet]) == math.ceil(2295 / 28) * math.ceil(1622 / 28)
    small = tmp_path / "b.png"
    Image.new("L", (400, 200), 255).save(small)
    assert weight([picture(small)]) == 15 * 8
    assert weight([text("x" * 800)]) == 100


def test_an_answer_without_some_of_the_pictures_is_refused(sheet):
    sent = [text("sheet"), sheet, sheet, sheet]
    arrived(sent, {"input_tokens": 2, "cache_creation_input_tokens": 3 * 4756 + 40})
    with pytest.raises(ClaudeError, match="pictures are missing"):
        arrived(
            sent,
            {"input_tokens": 2, "cache_creation_input_tokens": 2 * 4756 + 40, "cache_read_input_tokens": 0},
        )
