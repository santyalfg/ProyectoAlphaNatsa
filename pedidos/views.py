from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.template.loader import render_to_string
from .models import Producto, Pedido, DetallePedido, Cliente, Remision, BorradorPedido
import json
from datetime import datetime
import pandas as pd
import openpyxl
from io import BytesIO
import uuid

# ========== VISTAS PRINCIPALES ==========

def index(request):
    return render(request, 'pedidos/index.html')

def gestionar_productos(request):
    return render(request, 'pedidos/gestionar_productos.html')

def gestionar_clientes(request):
    return render(request, 'pedidos/gestionar_clientes.html')

def historial_pedidos(request):
    return render(request, 'pedidos/historial_pedidos.html')

# ========== PRODUCTOS ==========

def listar_productos(request):
    productos = Producto.objects.filter(activo=True).values(
        'id', 'nombre', 'descripcion', 'distribuidor', 
        'precio_compra', 'precio_venta', 'stock'
    )
    return JsonResponse(list(productos), safe=False)

@csrf_exempt
def crear_producto(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        producto = Producto.objects.create(
            nombre=data['nombre'],
            descripcion=data.get('descripcion', ''),
            distribuidor=data.get('distribuidor', ''),
            precio_compra=data['precio_compra'],
            precio_venta=data['precio_venta'],
            stock=data.get('stock', 0),
            activo=True
        )
        return JsonResponse({
            'success': True,
            'producto': {
                'id': producto.id,
                'nombre': producto.nombre,
                'distribuidor': producto.distribuidor,
                'precio_compra': str(producto.precio_compra),
                'precio_venta': str(producto.precio_venta),
                'stock': producto.stock
            }
        })
    return JsonResponse({'success': False}, status=400)

@csrf_exempt
def editar_producto(request, producto_id):
    if request.method == 'PUT':
        data = json.loads(request.body)
        producto = get_object_or_404(Producto, id=producto_id)
        
        producto.nombre = data.get('nombre', producto.nombre)
        producto.descripcion = data.get('descripcion', producto.descripcion)
        producto.distribuidor = data.get('distribuidor', producto.distribuidor)
        producto.precio_compra = data.get('precio_compra', producto.precio_compra)
        producto.precio_venta = data.get('precio_venta', producto.precio_venta)
        producto.stock = data.get('stock', producto.stock)
        producto.save()
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

@csrf_exempt
def eliminar_producto(request, producto_id):
    if request.method == 'DELETE':
        producto = get_object_or_404(Producto, id=producto_id)
        producto.activo = False
        producto.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

def buscar_productos(request):
    query = request.GET.get('q', '')
    if query:
        productos = Producto.objects.filter(
            nombre__icontains=query, 
            activo=True
        ).values('id', 'nombre', 'precio_venta')[:10]
        return JsonResponse(list(productos), safe=False)
    return JsonResponse([], safe=False)

# ========== CLIENTES ==========

def listar_clientes(request):
    clientes = Cliente.objects.filter(activo=True).values(
        'id', 'nombre', 'ciudad', 'telefono'
    )
    return JsonResponse(list(clientes), safe=False)

@csrf_exempt
def crear_cliente(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        cliente = Cliente.objects.create(
            nombre=data['nombre'],
            ciudad=data['ciudad'],
            telefono=data['telefono'],
            activo=True
        )
        return JsonResponse({
            'success': True,
            'cliente': {
                'id': cliente.id,
                'nombre': cliente.nombre
            }
        })
    return JsonResponse({'success': False}, status=400)

@csrf_exempt
def editar_cliente(request, cliente_id):
    if request.method == 'PUT':
        data = json.loads(request.body)
        cliente = get_object_or_404(Cliente, id=cliente_id)
        
        cliente.nombre = data.get('nombre', cliente.nombre)
        cliente.ciudad = data.get('ciudad', cliente.ciudad)
        cliente.telefono = data.get('telefono', cliente.telefono)
        cliente.save()
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

@csrf_exempt
def eliminar_cliente(request, cliente_id):
    if request.method == 'DELETE':
        cliente = get_object_or_404(Cliente, id=cliente_id)
        cliente.activo = False
        cliente.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

def detalle_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)
    pedidos = Pedido.objects.filter(cliente=cliente).order_by('-fecha_creacion')[:10]
    
    pedidos_data = []
    for pedido in pedidos:
        pedidos_data.append({
            'id': pedido.id,
            'fecha': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
            'total': str(pedido.total),
            'tiene_remision': hasattr(pedido, 'remision')
        })
    
    return JsonResponse({
        'cliente': {
            'nombre': cliente.nombre,
            'ciudad': cliente.ciudad,
            'telefono': cliente.telefono
        },
        'pedidos': pedidos_data
    })

def buscar_clientes(request):
    query = request.GET.get('q', '')
    if query:
        clientes = Cliente.objects.filter(
            nombre__icontains=query, 
            activo=True
        ).values('id', 'nombre', 'ciudad')[:10]
        return JsonResponse(list(clientes), safe=False)
    return JsonResponse([], safe=False)

# ========== PEDIDOS Y REMISIONES ==========

@csrf_exempt
def crear_pedido(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        
        # Obtener cliente
        cliente = None
        if data.get('cliente_id'):
            cliente = Cliente.objects.get(id=data['cliente_id'])
            cliente_nombre = cliente.nombre
        else:
            cliente_nombre = data.get('cliente_nombre', 'Cliente')
        
        # Crear pedido
        pedido = Pedido.objects.create(
            cliente=cliente,
            cliente_nombre=cliente_nombre,
            total=data.get('total', 0)
        )
        
        # Crear detalles del pedido
        for item in data.get('items', []):
            producto = Producto.objects.get(id=item['producto_id'])
            DetallePedido.objects.create(
                pedido=pedido,
                producto=producto,
                cantidad=item['cantidad'],
                precio_unitario=producto.precio_venta
            )
        
        # Agrupar por distribuidor
        distribuidores_agrupados = pedido.agrupar_por_distribuidor()
        
        # Generar mensaje por distribuidor
        mensajes_por_distribuidor = {}
        for distribuidor, productos in distribuidores_agrupados.items():
            mensaje_dist = "Buenas tardes necesito:\n"
            for prod in productos:
                mensaje_dist += f"* {prod['producto']} ({prod['cantidad']})\n"
            mensaje_dist += "Gracias"
            mensajes_por_distribuidor[distribuidor] = mensaje_dist
        
        pedido.mensaje_generado = "\n\n".join([f"{dist}:\n{msg}" for dist, msg in mensajes_por_distribuidor.items()])
        pedido.save()
        
        # Crear remisión si hay cliente
        remision_id = None
        if cliente:
            numero_remision = Remision.obtener_siguiente_numero()
            remision = Remision.objects.create(
                numero_remision=numero_remision,
                pedido=pedido,
                cliente=cliente,
                total=pedido.total
            )
            remision_id = remision.id
        
        return JsonResponse({
            'success': True,
            'pedido_id': pedido.id,
            'remision_id': remision_id,
            'mensajes_distribuidores': mensajes_por_distribuidor
        })
    
    return JsonResponse({'success': False}, status=400)

def ver_remision(request, remision_id):
    remision = get_object_or_404(Remision, id=remision_id)
    return render(request, 'pedidos/remision.html', {'remision': remision})

def descargar_remision_pdf(request, remision_id):
    # Aquí implementarías la generación de PDF
    # Por ahora retornamos un placeholder
    return HttpResponse("PDF en desarrollo", content_type='application/pdf')

def listar_remisiones(request):
    remisiones = Remision.objects.all().select_related('cliente', 'pedido')
    data = []
    for r in remisiones:
        data.append({
            'id': r.id,
            'numero': r.numero_remision,
            'fecha': r.fecha_creacion.strftime('%d/%m/%Y'),
            'cliente': r.cliente.nombre,
            'total': str(r.total)
        })
    return JsonResponse(data, safe=False)

# ========== IMPORTACION MASIVA DE PRODUCTOS ==========

def importar_productos_vista(request):
    """Vista para la página de importación"""
    return render(request, 'pedidos/importar_productos.html')

@csrf_exempt
def importar_productos_excel(request):
    """Procesa el archivo Excel y carga los productos"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=400)
    
    if 'archivo' not in request.FILES:
        return JsonResponse({'success': False, 'error': 'No se ha enviado ningún archivo'}, status=400)
    
    archivo = request.FILES['archivo']
    distribuidor = request.POST.get('distribuidor', 'Sin especificar')
    
    # Validar extensión
    nombre_archivo = archivo.name.lower()
    if not (nombre_archivo.endswith('.xlsx') or nombre_archivo.endswith('.xls') or nombre_archivo.endswith('.csv')):
        return JsonResponse({
            'success': False, 
            'error': 'Formato de archivo no válido. Use .xlsx, .xls o .csv'
        }, status=400)
    
    try:
        # Leer el archivo según su tipo
        if nombre_archivo.endswith('.csv'):
            df = pd.read_csv(archivo)
        else:
            df = pd.read_excel(archivo)
        
        # Validar que tenga las columnas necesarias
        columnas_requeridas = ['nombre', 'precio_compra', 'precio_venta']
        columnas_archivo = [col.lower().strip() for col in df.columns]
        
        # Mapeo flexible de nombres de columnas
        mapeo_columnas = {}
        for col_req in columnas_requeridas:
            encontrada = False
            for col_arch in df.columns:
                col_arch_lower = col_arch.lower().strip()
                if col_req in col_arch_lower or col_arch_lower in col_req:
                    mapeo_columnas[col_req] = col_arch
                    encontrada = True
                    break
            
            if not encontrada:
                return JsonResponse({
                    'success': False,
                    'error': f'Falta la columna requerida: {col_req}. Columnas encontradas: {", ".join(df.columns)}'
                }, status=400)
        
        # Procesar productos
        productos_creados = 0
        productos_actualizados = 0
        productos_error = []
        
        for index, row in df.iterrows():
            try:
                nombre = str(row[mapeo_columnas['nombre']]).strip()
                precio_compra = float(row[mapeo_columnas['precio_compra']])
                precio_venta = float(row[mapeo_columnas['precio_venta']])
                
                # Validar datos
                if not nombre or nombre.lower() == 'nan':
                    productos_error.append({
                        'fila': index + 2,
                        'error': 'Nombre vacío'
                    })
                    continue
                
                if precio_compra <= 0 or precio_venta <= 0:
                    productos_error.append({
                        'fila': index + 2,
                        'error': f'{nombre}: Precios deben ser mayores a 0'
                    })
                    continue
                
                # Obtener descripción si existe
                descripcion = ''
                if 'descripcion' in [col.lower() for col in df.columns]:
                    for col in df.columns:
                        if 'descripcion' in col.lower():
                            descripcion = str(row[col]).strip() if pd.notna(row[col]) else ''
                            break
                
                # Buscar si el producto ya existe (por nombre y distribuidor)
                producto_existente = Producto.objects.filter(
                    nombre__iexact=nombre,
                    distribuidor=distribuidor,
                    activo=True
                ).first()
                
                if producto_existente:
                    # Actualizar producto existente
                    producto_existente.precio_compra = precio_compra
                    producto_existente.precio_venta = precio_venta
                    if descripcion:
                        producto_existente.descripcion = descripcion
                    producto_existente.save()
                    productos_actualizados += 1
                else:
                    # Crear nuevo producto
                    Producto.objects.create(
                        nombre=nombre,
                        descripcion=descripcion,
                        distribuidor=distribuidor,
                        precio_compra=precio_compra,
                        precio_venta=precio_venta,
                        stock=0,
                        activo=True
                    )
                    productos_creados += 1
                    
            except Exception as e:
                productos_error.append({
                    'fila': index + 2,
                    'error': f'Error al procesar: {str(e)}'
                })
        
        return JsonResponse({
            'success': True,
            'resumen': {
                'creados': productos_creados,
                'actualizados': productos_actualizados,
                'errores': len(productos_error),
                'total_procesado': productos_creados + productos_actualizados,
                'detalles_errores': productos_error[:10]  # Primeros 10 errores
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Error al procesar el archivo: {str(e)}'
        }, status=500)

@csrf_exempt
def descargar_plantilla_excel(request):
    """Genera una plantilla Excel de ejemplo para importar productos"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"
    
    # Encabezados
    headers = ['nombre', 'precio_compra', 'precio_venta', 'descripcion']
    header_fill = PatternFill(start_color="98151E", end_color="98151E", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header.upper())
        cell.fill = header_fill
        cell.font = header_font
    
    # Ejemplos
    ejemplos = [
        ['Martillo', 15000, 25000, 'Martillo de carpintero'],
        ['Tornillo 1/2', 500, 800, 'Tornillo acero inoxidable'],
        ['Pintura blanca', 45000, 65000, 'Pintura latex interior']
    ]
    
    for row_num, ejemplo in enumerate(ejemplos, 2):
        for col_num, valor in enumerate(ejemplo, 1):
            ws.cell(row=row_num, column=col_num, value=valor)
    
    # Ajustar ancho de columnas
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 40
    
    # Guardar en memoria
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=plantilla_productos.xlsx'
    
    return response

# ========== HISTORIAL DE PEDIDOS ==========

def listar_pedidos_api(request):
    pedidos = Pedido.objects.all().select_related('cliente').order_by('-fecha_creacion')
    data = []
    for p in pedidos:
        data.append({
            'id': p.id,
            'fecha': p.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
            'cliente': p.cliente.nombre if p.cliente else p.cliente_nombre,
            'total': float(p.total),
            'tiene_remision': hasattr(p, 'remision')
        })
    return JsonResponse(data, safe=False)

def detalle_pedido(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    detalles = pedido.detalles.all()
    
    productos = []
    for detalle in detalles:
        productos.append({
            'producto': detalle.producto.nombre,
            'distribuidor': detalle.producto.distribuidor,
            'cantidad': detalle.cantidad,
            'precio_unitario': float(detalle.precio_unitario),
            'subtotal': float(detalle.subtotal)
        })
    
    # Agrupar por distribuidor
    distribuidores_agrupados = pedido.agrupar_por_distribuidor()
    
    # Generar mensajes por distribuidor
    mensajes_por_distribuidor = {}
    for distribuidor, prods in distribuidores_agrupados.items():
        mensaje = "Buenas tardes necesito:\n"
        for prod in prods:
            mensaje += f"* {prod['producto']} ({prod['cantidad']})\n"
        mensaje += "Gracias"
        mensajes_por_distribuidor[distribuidor] = mensaje
    
    return JsonResponse({
        'pedido': {
            'id': pedido.id,
            'fecha': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
            'cliente': pedido.cliente.nombre if pedido.cliente else pedido.cliente_nombre,
            'total': float(pedido.total),
            'tiene_remision': hasattr(pedido, 'remision'),
            'remision_id': pedido.remision.id if hasattr(pedido, 'remision') else None
        },
        'productos': productos,
        'mensajes_distribuidores': mensajes_por_distribuidor
    })

# ========== GESTION DE BORRADORES DE PEDIDOS ==========

def obtener_sesion_id(request):
    """Obtiene o crea un ID de sesión único para el usuario"""
    if 'draft_session_id' not in request.session:
        request.session['draft_session_id'] = str(uuid.uuid4())
    return request.session['draft_session_id']

@csrf_exempt
def guardar_borrador(request):
    """Guarda el estado actual del pedido como borrador"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=400)
    
    try:
        data = json.loads(request.body)
        sesion_id = obtener_sesion_id(request)
        
        # Buscar o crear borrador para esta sesión
        borrador, created = BorradorPedido.objects.get_or_create(
            sesion_id=sesion_id,
            defaults={
                'carrito_json': '[]',
                'cliente_nombre': ''
            }
        )
        
        # Actualizar datos del borrador
        if data.get('cliente_id'):
            try:
                borrador.cliente = Cliente.objects.get(id=data['cliente_id'])
                borrador.cliente_nombre = borrador.cliente.nombre
            except Cliente.DoesNotExist:
                pass
        else:
            borrador.cliente = None
            borrador.cliente_nombre = data.get('cliente_nombre', '')
        
        # Guardar carrito
        borrador.set_carrito(data.get('carrito', []))
        borrador.save()
        
        return JsonResponse({
            'success': True,
            'borrador_id': borrador.id,
            'mensaje': 'Borrador guardado exitosamente'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

def cargar_borrador(request):
    """Carga el borrador más reciente del usuario"""
    try:
        sesion_id = obtener_sesion_id(request)
        
        # Buscar el borrador más reciente
        borrador = BorradorPedido.objects.filter(sesion_id=sesion_id).first()
        
        if not borrador:
            return JsonResponse({
                'success': True,
                'tiene_borrador': False
            })
        
        # Preparar datos del cliente
        cliente_data = None
        if borrador.cliente:
            cliente_data = {
                'id': borrador.cliente.id,
                'nombre': borrador.cliente.nombre,
                'ciudad': borrador.cliente.ciudad,
                'telefono': borrador.cliente.telefono
            }
        
        # Obtener carrito
        carrito = borrador.get_carrito()
        
        return JsonResponse({
            'success': True,
            'tiene_borrador': True,
            'borrador': {
                'id': borrador.id,
                'cliente': cliente_data,
                'cliente_nombre': borrador.cliente_nombre,
                'carrito': carrito,
                'fecha_actualizacion': borrador.fecha_actualizacion.strftime('%d/%m/%Y %H:%M')
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
def eliminar_borrador(request):
    """Elimina el borrador actual (después de crear el pedido)"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=400)
    
    try:
        sesion_id = obtener_sesion_id(request)
        BorradorPedido.objects.filter(sesion_id=sesion_id).delete()
        
        return JsonResponse({
            'success': True,
            'mensaje': 'Borrador eliminado'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)