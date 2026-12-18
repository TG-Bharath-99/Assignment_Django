from rest_framework.permissions import SAFE_METHODS, BasePermission


class Owner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.created_by_id == request.user.pk


class DirectoryAccess(Owner):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS or request.user.is_superuser:
            return True
        return super().has_object_permission(request, view, obj)
