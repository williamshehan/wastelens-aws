# src/report_generator.py

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models import ScanReport


def generate_html_report(report: ScanReport, output_folder: str = "reports") -> str:
    """
    Renders a ScanReport into an HTML file and saves it locally.

    Args:
        report: ScanReport object containing all scan results.
        output_folder: Folder where the HTML file should be written.

    Returns:
        Full path to the generated HTML report file as a string.
    """
    template_dir = Path(__file__).resolve().parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"])
    )

    template = env.get_template("report.html.j2")

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    output_path = Path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    full_path = output_path / filename

    html = template.render(
        report=report,
        generated_at=generated_at
    )

    full_path.write_text(html, encoding="utf-8")

    return str(full_path)