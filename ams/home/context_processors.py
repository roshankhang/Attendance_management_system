from .models import Stream, Batch


def allowed_programs(request):
    return {
        'admin_allowed_programs': Stream.objects.all(),
        'admin_allowed_batches': Batch.objects.all(),
    }
