from django.contrib import admin
from .models import Producto, Pedido, DetallePedido

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'precio_compra', 'precio_venta', 'stock', 'activo']
    search_fields = ['nombre']
    list_filter = ['activo']

class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0

@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ['id', 'cliente_nombre', 'fecha_creacion', 'total']
    inlines = [DetallePedidoInline]
    readonly_fields = ['mensaje_generado']