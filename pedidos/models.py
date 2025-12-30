from django.db import models
from django.utils import timezone
import json

class Cliente(models.Model):
    nombre = models.CharField(max_length=200)
    ciudad = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20)
    fecha_creacion = models.DateTimeField(default=timezone.now)
    activo = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class Producto(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    distribuidor = models.CharField(max_length=200, default='')
    precio_compra = models.DecimalField(max_digits=10, decimal_places=2)
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class BorradorPedido(models.Model):
    """
    Almacena temporalmente pedidos en progreso para evitar pérdida de datos.
    Se asocia a la sesión del usuario para recuperar el borrador después.
    """
    sesion_id = models.CharField(max_length=100, db_index=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.SET_NULL, null=True, blank=True)
    cliente_nombre = models.CharField(max_length=200, blank=True)
    
    # Almacenamos el carrito como JSON
    carrito_json = models.TextField(default='[]')
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-fecha_actualizacion']
        verbose_name = 'Borrador de Pedido'
        verbose_name_plural = 'Borradores de Pedidos'
    
    def __str__(self):
        return f"Borrador {self.id} - {self.cliente_nombre or 'Sin cliente'}"
    
    def get_carrito(self):
        """Retorna el carrito como lista de Python"""
        try:
            return json.loads(self.carrito_json)
        except:
            return []
    
    def set_carrito(self, carrito_list):
        """Guarda el carrito desde una lista de Python"""
        self.carrito_json = json.dumps(carrito_list)
    
    def calcular_total(self):
        """Calcula el total del borrador"""
        carrito = self.get_carrito()
        total = sum(item.get('precio', 0) * item.get('cantidad', 0) for item in carrito)
        return total


class Pedido(models.Model):
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='pedidos', null=True)
    cliente_nombre = models.CharField(max_length=200)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    mensaje_generado = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Pedido {self.id} - {self.cliente_nombre}"
    
    def agrupar_por_distribuidor(self):
        """Agrupa los productos del pedido por distribuidor"""
        distribuidores = {}
        for detalle in self.detalles.all():
            dist = detalle.producto.distribuidor or 'Sin distribuidor'
            if dist not in distribuidores:
                distribuidores[dist] = []
            distribuidores[dist].append({
                'producto': detalle.producto.nombre,
                'cantidad': detalle.cantidad,
                'precio': detalle.precio_unitario,
                'subtotal': detalle.subtotal
            })
        return distribuidores


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad}"


class Remision(models.Model):
    numero_remision = models.IntegerField(unique=True)
    pedido = models.OneToOneField(Pedido, on_delete=models.CASCADE, related_name='remision')
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        ordering = ['-numero_remision']
        verbose_name = 'Remisión'
        verbose_name_plural = 'Remisiones'
    
    def __str__(self):
        return f"Remisión {self.numero_remision}"
    
    @classmethod
    def obtener_siguiente_numero(cls):
        """Obtiene el siguiente número consecutivo de remisión"""
        ultima = cls.objects.order_by('-numero_remision').first()
        return (ultima.numero_remision + 1) if ultima else 1883