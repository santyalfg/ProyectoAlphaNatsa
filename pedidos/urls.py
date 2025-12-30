from django.urls import path
from . import views

app_name = 'pedidos'

urlpatterns = [
    # Página principal
    path('', views.index, name='index'),
    
    # Gestión de productos
    path('productos/', views.gestionar_productos, name='gestionar_productos'),
    path('api/productos/listar/', views.listar_productos, name='listar_productos'),
    path('api/productos/crear/', views.crear_producto, name='crear_producto'),
    path('api/productos/<int:producto_id>/editar/', views.editar_producto, name='editar_producto'),
    path('api/productos/<int:producto_id>/eliminar/', views.eliminar_producto, name='eliminar_producto'),
    
    # Importación masiva de productos
    path('productos/importar/', views.importar_productos_vista, name='importar_productos_vista'),
    path('api/productos/importar/', views.importar_productos_excel, name='importar_productos_excel'),
    path('api/productos/plantilla/', views.descargar_plantilla_excel, name='descargar_plantilla_excel'),
    
    # Gestión de clientes
    path('clientes/', views.gestionar_clientes, name='gestionar_clientes'),
    path('api/clientes/listar/', views.listar_clientes, name='listar_clientes'),
    path('api/clientes/crear/', views.crear_cliente, name='crear_cliente'),
    path('api/clientes/<int:cliente_id>/editar/', views.editar_cliente, name='editar_cliente'),
    path('api/clientes/<int:cliente_id>/eliminar/', views.eliminar_cliente, name='eliminar_cliente'),
    path('api/clientes/<int:cliente_id>/detalle/', views.detalle_cliente, name='detalle_cliente'),
    
    # Búsqueda y pedidos
    path('buscar-productos/', views.buscar_productos, name='buscar_productos'),
    path('buscar-clientes/', views.buscar_clientes, name='buscar_clientes'),
    path('crear-pedido/', views.crear_pedido, name='crear_pedido'),
    
    # Remisiones
    path('remision/<int:remision_id>/', views.ver_remision, name='ver_remision'),
    path('remision/<int:remision_id>/pdf/', views.descargar_remision_pdf, name='descargar_remision_pdf'),
    path('api/remisiones/listar/', views.listar_remisiones, name='listar_remisiones'),
    
    # Historial de pedidos
    path('historial/', views.historial_pedidos, name='historial_pedidos'),
    path('api/pedidos/listar/', views.listar_pedidos_api, name='listar_pedidos_api'),
    path('api/pedidos/<int:pedido_id>/detalle/', views.detalle_pedido, name='detalle_pedido'),
    
    # Gestión de borradores (NUEVO)
    path('api/borrador/guardar/', views.guardar_borrador, name='guardar_borrador'),
    path('api/borrador/cargar/', views.cargar_borrador, name='cargar_borrador'),
    path('api/borrador/eliminar/', views.eliminar_borrador, name='eliminar_borrador'),
]