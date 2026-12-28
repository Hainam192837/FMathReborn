from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from judge.models import Problem, WikiPage

FOLDERS = {
    "thuat-toan": WikiPage.ALGORITHM,
    "cong-thuc": WikiPage.FORMULA,
    "meo": WikiPage.TIP,
    "ham": WikiPage.FUNCTION,
}


def read_file(path):
    """wiki/<folder>/<number>-<slug>.md: lines "name: value" between two "---", then the page itself in Markdown."""
    number, slug = path.stem.split("-", 1)
    try:
        start, head, content = path.read_text(encoding="utf-8").split("---\n", 2)
        fields = dict(line.split(": ", 1) for line in head.splitlines())
    except ValueError as error:
        raise CommandError(f"{path}: cannot read the lines at the top") from error
    problems = fields.pop("problems", "").split()
    fields.update(slug=slug, section=FOLDERS[path.parent.name], order=int(number), content=content.strip() + "\n")
    return fields, problems


class Command(BaseCommand):
    help = "Puts the pages of the folder wiki/ on the site. Pages that are there already stay as they are."

    def add_arguments(self, parser):
        parser.add_argument(
            "--overwrite", action="store_true", help="write over the pages on the site too, changes made there are lost"
        )

    def handle(self, *args, overwrite=False, **options):
        written = kept = 0
        for path in sorted(Path(settings.BASE_DIR, "wiki").glob("*/*.md")):
            fields, problems = read_file(path)
            page = WikiPage.objects.filter(slug=fields["slug"]).first()
            if page is not None and not overwrite:
                kept += 1
                continue
            page = page or WikiPage()
            for name, value in fields.items():
                setattr(page, name, value)
            page.full_clean()
            page.save()
            page.problems.set(Problem.objects.filter(code__in=problems))
            written += 1
        self.stdout.write(f"{written} pages written, {kept} left as they are")
