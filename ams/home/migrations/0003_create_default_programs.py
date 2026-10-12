from django.db import migrations


def create_programs(apps, schema_editor):
    Program = apps.get_model('home', 'Program')
    defaults = [
        ('Bachelor of Information Technology', 'bit'),
        ('Bachelor of Public Health', 'bph'),
        ('B.Tech Ed (IT)', 'b_tech_ed_it'),
    ]
    for name, code in defaults:
        Program.objects.update_or_create(code=code, defaults={'name': name})


class Migration(migrations.Migration):

    dependencies = [
        ('home', '0002_program_routine_student'),
    ]

    operations = [
        migrations.RunPython(create_programs, reverse_code=migrations.RunPython.noop),
    ]
