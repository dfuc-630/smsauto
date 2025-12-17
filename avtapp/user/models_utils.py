from django.contrib.auth.models import User, Group
def sync_user_profile(data):
    existed = User.objects.filter(
        email=data['email']
    ).first()
    if not existed:
        return None
    else:
        existed.first_name = data['first_name']
        existed.last_name=data['last_name']
        existed.save()
        return existed 