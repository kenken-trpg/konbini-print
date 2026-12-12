import io
from types import SimpleNamespace

import pytest
from PIL import Image

from src import InputFile, PRESETS, process_files
from src.image_convert import convert_image
from src.office import office_pdf
from src.precheck import probe_input, split_advice


def image(mode="RGB", **options):
    data = io.BytesIO()
    Image.new(mode, (80, 50)).save(data, "JPEG", **options)
    return data.getvalue()


def test_filename_changes_only_when_stem_changes():
    assert not probe_input(InputFile("a.b.jpg", image())).name_will_change
    changed = probe_input(InputFile("a:b.jpg", image()))
    assert changed.name_will_change and "a:b → a_b" in changed.notes[-1]


def test_advice_respects_selected_unit():
    assert not split_advice(30, False, 50)
    assert "NW A4 は 50 ページずつで 2 ファイル" in split_advice(51, False, 50)
    assert "A4" not in split_advice(51, True, 50)
    assert not split_advice(51, True, 30)
    assert "セブン" in split_advice(100, False, 50)
    assert "入力上限" in split_advice(101, True, 30)


def test_crop_before_canvas_and_after_orientation():
    exif = Image.Exif()
    exif[274] = 6
    src = InputFile("x.jpg", image(exif=exif), (10, 5, 40, 75))
    out = process_files([src], PRESETS["both_l"])
    assert not out.errors and out.outputs[0].height > out.outputs[0].width
    with pytest.raises(ValueError, match="範囲"):
        convert_image(src.data, src.name, None, crop_box=(0, 0, 70, 10))


def test_invalid_profile_has_visible_fallback():
    result = convert_image(image("CMYK", icc_profile=b"invalid"), "test.jpg", None)
    assert any("RGB" in msg for msg in result.warnings)
    assert Image.open(io.BytesIO(result.data)).mode == "RGB"


@pytest.mark.parametrize("ext", ["docx", "xlsx", "pptx"])
def test_isolated_office_conversion(monkeypatch, ext):
    def run(cmd, **kwargs):
        assert "--network=none" in cmd and "--read-only" in cmd
        assert cmd[-1] == ext and "private" not in str(cmd)
        kwargs["stdout"].write(b"%PDF-1.7")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr("src.office.subprocess.run", run)
    out = office_pdf(InputFile("private." + ext, b"PK\x03\x04"))
    assert out.name == "private.pdf"


def test_office_rejects_invalid_data():
    with pytest.raises(ValueError):
        office_pdf(InputFile("invalid.docx", b"invalid"))
