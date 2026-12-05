import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

# Create superuser - signature: create_superuser(email, password=None, **extra)
try:
    u = User.objects.create_superuser(
        'principal@noorquran.example.com',
        'principal123'
    )
    # Set role if the model has it
    if hasattr(u, 'role'):
        u.role = 'admin'
        u.save(update_fields=['role'])
    print('Superuser created successfully:')
    print(f'  Email: {u.email}')
    print(f'  Role: {u.role if hasattr(u, "role") else "N/A"}')
    print(f'  Is superuser: {u.is_superuser}')
    print(f'  Is staff: {u.is_staff}')
    # Print the identifier field (email is the USERNAME_FIELD for custom users)
    print(f'  User identifier: {getattr(u, "email", "N/A")}')
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
