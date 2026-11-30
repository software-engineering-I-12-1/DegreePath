"""Course options and code validation backed by the imported catalog."""

from catalog.models import Course, DegreeProgram

_STUB_MAJORS = [
    'Computer Science (BS)',
    'Computer Science (BA)',
]


def get_majors():
    return list(_STUB_MAJORS)


def get_minors():
    """Imported degree programs of kind 'minor' (US-08)."""
    return list(DegreeProgram.objects.filter(kind='minor').order_by('name').values_list('name', flat=True))


def get_courses():
    return list(Course.objects.values('code', 'title').order_by('code'))


def existing_codes(codes):
    """Return the subset of `codes` that exist in the catalog."""
    return set(Course.objects.filter(code__in=codes).values_list('code', flat=True))