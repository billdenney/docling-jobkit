"""``md_traverse_pictures`` must reach the markdown serializer on every export path.

The option is declared on ``ConvertDocumentsOptions`` in Docling, but the markdown body
is produced here. The children of a picture hold the text that the layout model found
inside it, such as the labels of a chart or the OCR text of a scanned page. Without the
option, that text is only in the JSON output.
"""

from pathlib import Path, PurePath

import pytest

from docling.datamodel.base_models import ConversionStatus, OutputFormat
from docling.datamodel.service.options import ConvertDocumentsOptions
from docling.datamodel.service.responses import DocumentResultItem
from docling.datamodel.service.targets import InBodyTarget
from docling_core.types.doc import DocItemLabel, ImageRefMode
from docling_core.types.doc.document import DoclingDocument

from docling_jobkit.convert.export import _materialize_document_exports
from docling_jobkit.convert.results import (
    _export_document_as_content,
    process_exportable_results,
)
from docling_jobkit.datamodel.exportable_document import ExportableDocument
from docling_jobkit.datamodel.task import Task

_PICTURE_TEXT = "Proportion of responders"
_BODY_TEXT = "The figure shows the responders in each group."


def _document_with_labelled_picture() -> ExportableDocument:
    doc = DoclingDocument(name="labelled-picture")
    doc.add_text(label=DocItemLabel.TEXT, text=_BODY_TEXT)
    picture = doc.add_picture()
    doc.add_text(label=DocItemLabel.TEXT, text=_PICTURE_TEXT, parent=picture)
    return ExportableDocument(
        file=PurePath("labelled-picture.pdf"),
        status=ConversionStatus.SUCCESS,
        document=doc,
    )


@pytest.mark.parametrize("traverse", [False, True])
def test_md_content_honors_traverse_pictures(traverse: bool):
    response = _export_document_as_content(
        _document_with_labelled_picture(),
        export_json=False,
        export_html=False,
        export_md=True,
        export_txt=False,
        export_doctags=False,
        export_doclang=False,
        image_mode=ImageRefMode.PLACEHOLDER,
        md_page_break_placeholder="",
        md_compact_tables=False,
        md_traverse_pictures=traverse,
        artifacts_dir=Path("artifacts"),
    )

    assert response.md_content is not None
    assert _BODY_TEXT in response.md_content
    assert (_PICTURE_TEXT in response.md_content) is traverse


@pytest.mark.parametrize("traverse", [False, True])
def test_markdown_file_honors_traverse_pictures(tmp_path: Path, traverse: bool):
    artifacts = _materialize_document_exports(
        _document_with_labelled_picture(),
        tmp_path,
        export_json=False,
        export_html=False,
        export_md=True,
        export_txt=False,
        export_doctags=False,
        export_doclang=False,
        export_dclx=False,
        image_export_mode=ImageRefMode.PLACEHOLDER,
        md_page_break_placeholder="",
        md_compact_tables=False,
        md_traverse_pictures=traverse,
        bundle_resources=False,
    )

    assert len(artifacts) == 1
    markdown = (tmp_path / "labelled-picture.md").read_text(encoding="utf-8")
    assert _BODY_TEXT in markdown
    assert (_PICTURE_TEXT in markdown) is traverse


@pytest.mark.parametrize("traverse", [False, True])
def test_in_body_result_honors_traverse_pictures(tmp_path: Path, traverse: bool):
    task = Task(
        task_id="task-1",
        target=InBodyTarget(),
        convert_options=ConvertDocumentsOptions(
            to_formats=[OutputFormat.MARKDOWN],
            image_export_mode=ImageRefMode.PLACEHOLDER,
            md_traverse_pictures=traverse,
        ),
    )

    result = process_exportable_results(
        task=task,
        exportable_documents=[_document_with_labelled_picture()],
        work_dir=tmp_path,
    )

    assert isinstance(result.result, DocumentResultItem)
    markdown = result.result.document.md_content or ""
    assert _BODY_TEXT in markdown
    assert (_PICTURE_TEXT in markdown) is traverse
