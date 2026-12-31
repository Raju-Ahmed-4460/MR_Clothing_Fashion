from django.contrib import admin
from .models import StockRequest, Ticket, AuditEvent
admin.site.register([StockRequest,Ticket])
@admin.register(AuditEvent)
class AuditAdmin(admin.ModelAdmin):
    list_display = ("actor","action","created_at")
    readonly_fields = ("actor","action","created_at")
    def has_add_permission(self,request):
        return False
    def has_delete_permission(self,request,obj=None):
        return False
