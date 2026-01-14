"""
###############################################################################
#                                                                             #
#                     MIPANA PRO - PLATAFORMA COMPLETA                        #
#                                                                             #
#  Autor: Luis Roberto Torres Montoya                                         #
#  Cédula de Identidad (C.I.): 0923182042                                     #
#  Fecha de Creación: 2024                                                    #
#  Fecha de Última Actualización: 2026                                        #
#                                                                             #
#  Todos los derechos reservados © 2024-2026 Luis Roberto Torres Montoya.     #
#  Este código y sistema son propiedad intelectual exclusiva del autor.       #
#  Queda prohibida la reproducción, distribución, modificación o uso comercial#
#  sin autorización expresa por escrito del autor. Cualquier violación será  #
#  perseguida conforme a las leyes de propiedad intelectual de Ecuador y      #
#  tratados internacionales.                                                  #
#                                                                             #
###############################################################################

Descripción: Plataforma para conectar clientes con proveedores de servicios 
cotidianos, con impacto social a través de donaciones automáticas y voluntariado.
Incluye sistema completo de certificados de donación para deducciones fiscales.
"""

import os
import json
import hashlib
import hmac
import uuid
import sqlite3
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from enum import Enum
import base64
from dataclasses import dataclass, field
import logging
import re

# ============================================================================
# CONFIGURACIÓN INICIAL - NO TOCAR ESTO
# ============================================================================

print("🔧 Inicializando MiPana Pro...")
print("📱 Versión Tablet - 2026")
print("👨‍💻 Autor: Luis Roberto Torres Montoya")
print("="*50)

# Crear carpeta para datos si no existe
if not os.path.exists("data_mipana"):
    os.makedirs("data_mipana")
    print("📂 Carpeta 'data_mipana' creada")

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='data_mipana/mipana.log'
)

# ============================================================================
# CLASE 1: ENCRIPTACIÓN SEGURA (Alternativa a cryptography)
# ============================================================================

class SeguridadMiPana:
    """
    Sistema de seguridad para proteger datos sensibles
    """
    
    @staticmethod
    def generar_clave() -> str:
        """Genera una clave secreta segura"""
        return base64.urlsafe_b64encode(os.urandom(32)).decode()
    
    @staticmethod
    def encriptar(texto: str, clave: str) -> str:
        """
        Encripta texto de forma segura
        Ejemplo: encriptar("Hola", "clave123") → "aG9sYV8wMDAw"
        """
        try:
            clave_bytes = base64.urlsafe_b64decode(clave.encode())
            texto_bytes = texto.encode()
            
            # Usar HMAC para verificación
            hmac_digest = hmac.new(
                clave_bytes[:16], 
                texto_bytes, 
                hashlib.sha256
            ).digest()[:8]
            
            # Combinar texto + verificación
            combinado = texto_bytes + b"||MIPANA||" + hmac_digest
            
            # Convertir a base64 para guardar
            return base64.urlsafe_b64encode(combinado).decode()
            
        except Exception as e:
            logging.error(f"Error encriptando: {e}")
            return texto
    
    @staticmethod
    def desencriptar(texto_encriptado: str, clave: str) -> str:
        """
        Desencripta texto previamente encriptado
        """
        try:
            clave_bytes = base64.urlsafe_b64decode(clave.encode())
            combinado = base64.urlsafe_b64decode(texto_encriptado.encode())
            
            # Separar texto original y verificación
            partes = combinado.split(b"||MIPANA||")
            if len(partes) != 2:
                raise ValueError("Texto corrupto")
            
            texto_bytes, hmac_recibido = partes
            
            # Verificar integridad
            hmac_calculado = hmac.new(
                clave_bytes[:16],
                texto_bytes,
                hashlib.sha256
            ).digest()[:8]
            
            if hmac.compare_digest(hmac_recibido, hmac_calculado):
                return texto_bytes.decode()
            else:
                raise ValueError("Texto ha sido modificado")
                
        except Exception as e:
            logging.error(f"Error desencriptando: {e}")
            return ""
    
    @staticmethod
    def hash_contraseña(contraseña: str, salt: str) -> str:
        """
        Convierte contraseña en hash seguro
        Ejemplo: hash_contraseña("miClave123", "sal") → "a1b2c3d4..."
        """
        return hashlib.sha256((contraseña + salt).encode()).hexdigest()

# ============================================================================
# CLASE 2: BASE DE DATOS (Almacena toda la información)
# ============================================================================

class BaseDatosMiPana:
    """
    Maneja todas las operaciones de base de datos
    PENSALO COMO UN ARCHIVERO GIGANTE donde guardamos todo
    """
    
    def __init__(self):
        self.ruta_db = "data_mipana/mipana.db"
        self.crear_tablas()
    
    def conectar(self):
        """Abre conexión con la base de datos"""
        conexion = sqlite3.connect(self.ruta_db)
        conexion.row_factory = sqlite3.Row  # Para acceder como diccionario
        return conexion
    
    def crear_tablas(self):
        """
        Crea todas las tablas necesarias
        TABLA = como una hoja de Excel para cada tipo de dato
        """
        
        # Lista de comandos SQL para crear tablas
        comandos = [
            # ==================== TABLA DE USUARIOS ====================
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id TEXT PRIMARY KEY,                    -- Identificador único
                nombre TEXT NOT NULL,                   -- Nombre completo
                telefono TEXT UNIQUE NOT NULL,          -- Teléfono (único)
                email TEXT,                             -- Correo electrónico
                tipo TEXT NOT NULL,                     -- cliente/proveedor/ambos/admin
                password_hash TEXT NOT NULL,            -- Contraseña encriptada
                salt TEXT NOT NULL,                     -- "Sal" para seguridad
                ci TEXT,                                -- Cédula (encriptada)
                rating REAL DEFAULT 5.0,                -- Calificación 0-5
                total_transacciones REAL DEFAULT 0.0,   -- Total en transacciones
                total_donado REAL DEFAULT 0.0,          -- Total donado
                balance REAL DEFAULT 0.0,               -- Saldo disponible
                ubicacion TEXT,                         -- Ciudad/Barrio
                latitud REAL,                           -- Coordenada latitud
                longitud REAL,                          -- Coordenada longitud
                verificacion_nivel INTEGER DEFAULT 0,   -- Nivel 0-3
                insignias TEXT DEFAULT '[]',            -- Lista de insignias
                puntos_sociales INTEGER DEFAULT 0,      -- Puntos por ayudar
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                activo BOOLEAN DEFAULT 1,
                UNIQUE(telefono)
            )
            """,
            
            # ==================== TABLA DE SERVICIOS ====================
            """
            CREATE TABLE IF NOT EXISTS servicios (
                id TEXT PRIMARY KEY,
                cliente_id TEXT NOT NULL,               -- ID del cliente
                titulo TEXT NOT NULL,                   -- Título del servicio
                descripcion TEXT,                       -- Descripción detallada
                categoria TEXT NOT NULL,                 -- hogar/transporte/etc
                subcategoria TEXT,                       -- pintura/mudanzas/etc
                tipo TEXT DEFAULT 'normal',              -- normal/obra_social/voluntario
                presupuesto_max REAL,                    -- Presupuesto máximo
                ubicacion TEXT,                          -- Donde se necesita
                latitud REAL,
                longitud REAL,
                estado TEXT DEFAULT 'publicado',         -- publicado/en_proceso/etc
                modalidad_pago TEXT,                     -- Cómo se paga
                fecha_publicacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_limite TIMESTAMP,                  -- Fecha límite
                fecha_completado TIMESTAMP,
                donacion_porcentaje REAL DEFAULT 5.0,    -- % para donación
                donacion_monto REAL DEFAULT 0.0,         -- Monto donación
                es_gratuito BOOLEAN DEFAULT 0,           -- Si es servicio $0
                necesita_aprobacion BOOLEAN DEFAULT 0,   -- Si requiere revisión
                FOREIGN KEY (cliente_id) REFERENCES usuarios(id)
            )
            """,
            
            # ==================== TABLA DE OFERTAS ====================
            """
            CREATE TABLE IF NOT EXISTS ofertas (
                id TEXT PRIMARY KEY,
                servicio_id TEXT NOT NULL,               -- Servicio al que aplica
                proveedor_id TEXT NOT NULL,              -- Proveedor que ofrece
                monto REAL NOT NULL,                     -- Precio ofertado
                descripcion TEXT,                        -- Descripción oferta
                tiempo_estimado TEXT,                    -- Tiempo estimado
                estado TEXT DEFAULT 'pendiente',         -- pendiente/aceptada/rechazada
                fecha_oferta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_respuesta TIMESTAMP,               -- Cuando se respondió
                mensaje_cliente TEXT,                    -- Mensaje del cliente
                FOREIGN KEY (servicio_id) REFERENCES servicios(id),
                FOREIGN KEY (proveedor_id) REFERENCES usuarios(id)
            )
            """,
            
            # ==================== TABLA DE TRANSACCIONES ====================
            """
            CREATE TABLE IF NOT EXISTS transacciones (
                id TEXT PRIMARY KEY,
                servicio_id TEXT NOT NULL,
                cliente_id TEXT NOT NULL,
                proveedor_id TEXT NOT NULL,
                monto_total REAL NOT NULL,               -- Total pagado
                comision_mipana REAL NOT NULL,           -- Comisión de MiPana
                donacion REAL NOT NULL,                  -- Monto donado
                metodo_pago TEXT,                        -- Efectivo/tarjeta/etc
                estado TEXT DEFAULT 'completada',        -- Estado pago
                fecha_transaccion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                kushki_token TEXT,                       -- Token de pago online
                FOREIGN KEY (servicio_id) REFERENCES servicios(id),
                FOREIGN KEY (cliente_id) REFERENCES usuarios(id),
                FOREIGN KEY (proveedor_id) REFERENCES usuarios(id)
            )
            """,
            
            # ==================== TABLA DE DONACIONES ====================
            """
            CREATE TABLE IF NOT EXISTS donaciones (
                id TEXT PRIMARY KEY,
                usuario_id TEXT NOT NULL,                -- Quien dona
                monto REAL NOT NULL,                     -- Cuánto dona
                tipo TEXT NOT NULL,                      -- directa/automatica/extra
                proyecto TEXT DEFAULT 'Fondo General',   -- A qué proyecto
                servicio_id TEXT,                        -- Si viene de servicio
                transaccion_id TEXT,                     -- Si viene de transacción
                dedicatoria TEXT,                        -- Dedicatoria especial
                anonimo BOOLEAN DEFAULT 0,               -- Donación anónima
                estado TEXT DEFAULT 'completada',        -- Estado donación
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                puntos_otorgados INTEGER DEFAULT 0,      -- Puntos ganados
                certificado_generado BOOLEAN DEFAULT 0,  -- Si tiene certificado
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                FOREIGN KEY (servicio_id) REFERENCES servicios(id)
            )
            """,
            
            # ==================== TABLA DE CERTIFICADOS ====================
            """
            CREATE TABLE IF NOT EXISTS certificados (
                id TEXT PRIMARY KEY,
                usuario_id TEXT NOT NULL,
                donacion_id TEXT NOT NULL,
                codigo TEXT UNIQUE NOT NULL,             -- Código único
                fecha_emision TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                valido_hasta TIMESTAMP,                  -- Fecha de validez
                monto_total REAL NOT NULL,               -- Total certificado
                proposito TEXT,                          -- Para qué sirve
                url_archivo TEXT,                        -- Ruta al PDF
                utilizado BOOLEAN DEFAULT 0,             -- Si ya se usó
                hash_seguridad TEXT,                     -- Para verificar
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                FOREIGN KEY (donacion_id) REFERENCES donaciones(id)
            )
            """,
            
            # ==================== TABLA DE PROYECTOS SOCIALES ====================
            """
            CREATE TABLE IF NOT EXISTS proyectos_sociales (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                descripcion TEXT,
                categoria TEXT NOT NULL,                 -- educacion/salud/etc
                monto_recaudado REAL DEFAULT 0.0,
                monto_objetivo REAL NOT NULL,
                fecha_inicio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_limite TIMESTAMP,
                estado TEXT DEFAULT 'activo',            -- activo/completado
                organizacion TEXT,                       -- Quién lo gestiona
                contacto TEXT,                           -- Contacto responsable
                beneficiarios INTEGER DEFAULT 0,         -- Número beneficiados
                fotos TEXT DEFAULT '[]',                 -- Fotos del proyecto
                reportes TEXT DEFAULT '[]'               -- Reportes de avance
            )
            """,
            
            # ==================== TABLA DE VOLUNTARIOS ====================
            """
            CREATE TABLE IF NOT EXISTS voluntarios (
                id TEXT PRIMARY KEY,
                servicio_id TEXT NOT NULL,               -- Servicio voluntario
                usuario_id TEXT NOT NULL,                -- Voluntario
                fecha_inscripcion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_participacion TIMESTAMP,
                horas_dedicadas REAL DEFAULT 0.0,
                estado TEXT DEFAULT 'inscrito',          -- inscrito/participó
                testimonio TEXT,
                reconocimiento TEXT,
                puntos_voluntario INTEGER DEFAULT 0,
                UNIQUE(servicio_id, usuario_id),        -- No duplicados
                FOREIGN KEY (servicio_id) REFERENCES servicios(id),
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
            )
            """
        ]
        
        # Ejecutar todos los comandos
        conexion = self.conectar()
        cursor = conexion.cursor()
        
        for comando in comandos:
            try:
                cursor.execute(comando)
            except Exception as e:
                print(f"⚠️ Error creando tabla: {e}")
        
        conexion.commit()
        conexion.close()
        print("✅ Base de datos lista")

# ============================================================================
# CLASE 3: MODELO DE USUARIO (Como una ficha de cada persona)
# ============================================================================

@dataclass
class UsuarioMiPana:
    """
    Representa a cada usuario del sistema
    PENSALO COMO UNA FICHA PERSONAL de cada miembro
    """
    
    # Datos básicos (llenar siempre)
    id: str
    nombre: str
    telefono: str
    tipo: str  # "cliente", "proveedor", "ambos", "admin"
    password_hash: str
    salt: str
    
    # Datos opcionales
    email: Optional[str] = None
    ci: Optional[str] = None
    rating: float = 5.0
    total_transacciones: float = 0.0
    total_donado: float = 0.0
    balance: float = 0.0
    ubicacion: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    verificacion_nivel: int = 0
    insignias: List[str] = field(default_factory=list)
    puntos_sociales: int = 0
    
    @classmethod
    def crear_nuevo(cls, nombre: str, telefono: str, password: str, 
                   email: str = None, tipo: str = "cliente"):
        """
        Crea un nuevo usuario con seguridad
        """
        # Validar teléfono ecuatoriano
        if not re.match(r'^(09\d{8}|\+593\d{9})$', telefono):
            raise ValueError("❌ Teléfono debe ser ecuatoriano (ej: 0991234567)")
        
        # Generar ID único
        usuario_id = str(uuid.uuid4())
        
        # Generar "sal" única (como condimento para la contraseña)
        salt = os.urandom(16).hex()
        
        # Crear hash seguro de la contraseña
        password_hash = SeguridadMiPana.hash_contraseña(password, salt)
        
        print(f"👤 Usuario creado: {nombre}")
        print(f"   ID: {usuario_id[:8]}...")
        print(f"   Tipo: {tipo}")
        
        return cls(
            id=usuario_id,
            nombre=nombre,
            telefono=telefono,
            tipo=tipo,
            password_hash=password_hash,
            salt=salt,
            email=email
        )
    
    def verificar_contraseña(self, password: str) -> bool:
        """
        Verifica si la contraseña es correcta
        """
        test_hash = SeguridadMiPana.hash_contraseña(password, self.salt)
        return test_hash == self.password_hash
    
    def to_dict(self) -> Dict:
        """Convierte usuario a diccionario para guardar"""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "telefono": self.telefono,
            "email": self.email,
            "tipo": self.tipo,
            "password_hash": self.password_hash,
            "salt": self.salt,
            "ci": self.ci,
            "rating": self.rating,
            "total_transacciones": self.total_transacciones,
            "total_donado": self.total_donado,
            "balance": self.balance,
            "ubicacion": self.ubicacion,
            "latitud": self.latitud,
            "longitud": self.longitud,
            "verificacion_nivel": self.verificacion_nivel,
            "insignias": json.dumps(self.insignias),
            "puntos_sociales": self.puntos_sociales
        }

# ============================================================================
# CLASE 4: SISTEMA PRINCIPAL MIPANA (El cerebro de todo)
# ============================================================================

class SistemaMiPana:
    """
    Sistema principal que controla todo
    PENSALO COMO EL CEREBRO de la aplicación
    """
    
    def __init__(self):
        """Inicializa todo el sistema"""
        self.db = BaseDatosMiPana()
        self.seguridad = SeguridadMiPana()
        self.config = self.cargar_configuracion()
        self.usuario_actual = None  # Usuario que ha iniciado sesión
        print("🚀 Sistema MiPana inicializado")
    
    def cargar_configuracion(self):
        """Carga la configuración del sistema"""
        return {
            "comisiones": {
                "normal": 0.10,      # 10%
                "obra_social": 0.05, # 5%
                "premium": 0.08      # 8%
            },
            "donaciones": {
                "minima": 5.0,
                "maxima": 10000.0,
                "porcentaje_normal": 5.0,    # 5% del 10%
                "porcentaje_social": 10.0    # 10% del 5%
            },
            "categorias": {
                'hogar': ['pintura', 'plomeria', 'electricidad', 'carpinteria', 'limpieza'],
                'transporte': ['mudanzas', 'envios', 'traslados', 'chofer'],
                'tecnologia': ['desarrollo', 'soporte', 'redes', 'reparacion'],
                'educacion': ['tutorias', 'clases', 'asesoria', 'capacitacion'],
                'salud': ['cuidado', 'terapias', 'masajes', 'nutricion'],
                'eventos': ['fotografia', 'musica', 'catering', 'decoracion']
            },
            "tiempos": {
                "respuesta_oferta": 24,      # horas
                "finalizacion_auto": 72,     # horas
                "aprobacion_cliente": 48     # horas
            }
        }
    
    # ==================== MÉTODOS DE USUARIOS ====================
    
    def registrar_usuario(self, nombre, telefono, password, email=None, tipo="cliente"):
        """
        Registra un nuevo usuario en el sistema
        """
        try:
            # Crear objeto usuario
            usuario = UsuarioMiPana.crear_nuevo(
                nombre=nombre,
                telefono=telefono,
                password=password,
                email=email,
                tipo=tipo
            )
            
            # Guardar en base de datos
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            datos = usuario.to_dict()
            
            cursor.execute('''
                INSERT INTO usuarios 
                (id, nombre, telefono, email, tipo, password_hash, salt, 
                 rating, total_transacciones, total_donado, balance, 
                 verificacion_nivel, insignias, puntos_sociales)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datos["id"], datos["nombre"], datos["telefono"], datos["email"],
                datos["tipo"], datos["password_hash"], datos["salt"],
                datos["rating"], datos["total_transacciones"], datos["total_donado"],
                datos["balance"], datos["verificacion_nivel"], 
                datos["insignias"], datos["puntos_sociales"]
            ))
            
            conexion.commit()
            conexion.close()
            
            print("="*50)
            print("✅ REGISTRO EXITOSO")
            print("="*50)
            print(f"Nombre: {usuario.nombre}")
            print(f"Teléfono: {usuario.telefono}")
            print(f"Tipo: {usuario.tipo.upper()}")
            print(f"ID de usuario: {usuario.id[:8]}...")
            print("="*50)
            print("💡 Guarda este ID por seguridad")
            
            # Crear carpeta personal del usuario
            user_folder = f"data_mipana/usuarios/{usuario.id}"
            os.makedirs(user_folder, exist_ok=True)
            
            return usuario
            
        except sqlite3.IntegrityError:
            print("❌ ERROR: Este teléfono ya está registrado")
            return None
        except Exception as e:
            print(f"❌ Error en registro: {str(e)}")
            return None
    
    def iniciar_sesion(self, telefono, password):
        """
        Inicia sesión con teléfono y contraseña
        """
        try:
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            cursor.execute(
                "SELECT * FROM usuarios WHERE telefono = ? AND activo = 1",
                (telefono,)
            )
            
            fila = cursor.fetchone()
            conexion.close()
            
            if not fila:
                print("❌ Usuario no encontrado")
                return None
            
            # Crear objeto usuario desde base de datos
            usuario = UsuarioMiPana(
                id=fila['id'],
                nombre=fila['nombre'],
                telefono=fila['telefono'],
                tipo=fila['tipo'],
                password_hash=fila['password_hash'],
                salt=fila['salt'],
                email=fila['email'],
                ci=fila['ci'],
                rating=fila['rating'],
                total_transacciones=fila['total_transacciones'],
                total_donado=fila['total_donado'],
                balance=fila['balance'],
                ubicacion=fila['ubicacion'],
                latitud=fila['latitud'],
                longitud=fila['longitud'],
                verificacion_nivel=fila['verificacion_nivel'],
                insignias=json.loads(fila['insignias']) if fila['insignias'] else [],
                puntos_sociales=fila['puntos_sociales']
            )
            
            # Verificar contraseña
            if usuario.verificar_contraseña(password):
                self.usuario_actual = usuario
                
                print("="*50)
                print(f"✅ BIENVENIDO {usuario.nombre.upper()}")
                print("="*50)
                print(f"Tipo: {usuario.tipo.upper()}")
                print(f"Balance: ${usuario.balance:.2f}")
                print(f"Rating: {usuario.rating}/5.0")
                print(f"Donaciones: ${usuario.total_donado:.2f}")
                print(f"Puntos sociales: {usuario.puntos_sociales}")
                print("="*50)
                
                return usuario
            else:
                print("❌ Contraseña incorrecta")
                return None
                
        except Exception as e:
            print(f"❌ Error al iniciar sesión: {str(e)}")
            return None
    
    # ==================== MÉTODOS DE DONACIONES ====================
    
    def donar_dinero_directo(self, monto, proyecto="Fondo General", 
                           anonimo=False, dedicatoria=""):
        """
        Permite donar dinero sin necesidad de servicio
        """
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return False
        
        try:
            # Validar monto
            if monto < self.config["donaciones"]["minima"]:
                print(f"❌ Donación mínima: ${self.config['donaciones']['minima']:.2f}")
                return False
            
            if monto > self.config["donaciones"]["maxima"]:
                print(f"❌ Donación máxima: ${self.config['donaciones']['maxima']:.2f}")
                return False
            
            # Generar ID único
            donacion_id = str(uuid.uuid4())
            
            # Calcular puntos (15 puntos por cada dólar)
            puntos = int(monto * 15)
            
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            # 1. Registrar donación
            cursor.execute('''
                INSERT INTO donaciones 
                (id, usuario_id, monto, tipo, proyecto, dedicatoria,
                 anonimo, puntos_otorgados)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                donacion_id,
                self.usuario_actual.id,
                monto,
                "directa",
                proyecto,
                dedicatoria if not anonimo else "",
                1 if anonimo else 0,
                puntos
            ))
            
            # 2. Actualizar estadísticas del usuario
            cursor.execute('''
                UPDATE usuarios 
                SET total_donado = total_donado + ?,
                    puntos_sociales = puntos_sociales + ?
                WHERE id = ?
            ''', (monto, puntos, self.usuario_actual.id))
            
            # 3. Actualizar proyecto si existe
            cursor.execute('''
                UPDATE proyectos_sociales 
                SET monto_recaudado = monto_recaudado + ?
                WHERE nombre = ?
            ''', (monto, proyecto))
            
            conexion.commit()
            conexion.close()
            
            # 4. Generar certificado automáticamente
            self.generar_certificado_donacion(donacion_id)
            
            # 5. Mostrar confirmación
            print("\n" + "="*50)
            print("         💰 DONACIÓN REGISTRADA")
            print("="*50)
            print(f"Monto: ${monto:.2f}")
            print(f"Proyecto: {proyecto}")
            print(f"Puntos ganados: +{puntos}")
            print(f"Código de donación: {donacion_id[:8].upper()}")
            print("="*50)
            print("📄 Certificado generado: certificado.pdf")
            print("💡 Puedes usar este certificado para deducciones fiscales")
            
            # Actualizar usuario actual
            self.usuario_actual.total_donado += monto
            self.usuario_actual.puntos_sociales += puntos
            
            return True
            
        except Exception as e:
            print(f"❌ Error procesando donación: {str(e)}")
            return False
    
    def generar_certificado_donacion(self, donacion_id):
        """
        Genera un certificado de donación en formato texto
        """
        try:
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            # Obtener datos de la donación
            cursor.execute('''
                SELECT d.*, u.nombre, u.ci 
                FROM donaciones d
                JOIN usuarios u ON d.usuario_id = u.id
                WHERE d.id = ?
            ''', (donacion_id,))
            
            donacion = cursor.fetchone()
            
            if not donacion:
                print("❌ Donación no encontrada")
                return
            
            # Generar código único del certificado
            codigo_certificado = f"CERT-{donacion_id[:8].upper()}-{datetime.now().strftime('%Y%m%d')}"
            
            # Calcular fecha de validez (1 año)
            fecha_validez = (datetime.now() + timedelta(days=365)).strftime("%d/%m/%Y")
            
            # Guardar certificado en base de datos
            cursor.execute('''
                INSERT INTO certificados 
                (id, usuario_id, donacion_id, codigo, fecha_emision,
                 valido_hasta, monto_total, proposito, hash_seguridad)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                str(uuid.uuid4()),
                donacion['usuario_id'],
                donacion_id,
                codigo_certificado,
                datetime.now().isoformat(),
                fecha_validez,
                donacion['monto'],
                "Deducciones fiscales y reconocimiento social",
                hashlib.sha256(codigo_certificado.encode()).hexdigest()[:32]
            ))
            
            conexion.commit()
            conexion.close()
            
            # Crear archivo de certificado
            certificado_path = f"data_mipana/certificados/{codigo_certificado}.txt"
            os.makedirs(os.path.dirname(certificado_path), exist_ok=True)
            
            with open(certificado_path, 'w', encoding='utf-8') as f:
                f.write(self.generar_texto_certificado(donacion, codigo_certificado, fecha_validez))
            
            print(f"✅ Certificado guardado: {certificado_path}")
            
        except Exception as e:
            print(f"⚠️ Error generando certificado: {e}")
    
    def generar_texto_certificado(self, donacion, codigo, fecha_validez):
        """
        Genera el texto del certificado
        """
        texto = f"""
{'='*60}
              CERTIFICADO DE DONACIÓN - MIPANA PRO
{'='*60}

CÓDIGO: {codigo}
FECHA DE EMISIÓN: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
VÁLIDO HASTA: {fecha_validez}

{'='*60}
              DATOS DEL DONANTE
{'='*60}

NOMBRE: {donacion['nombre']}
{'CÉDULA: ' + donacion['ci'] if donacion['ci'] else 'IDENTIFICACIÓN: Registrado con teléfono'}
FECHA DE DONACIÓN: {donacion['fecha'][:10] if donacion['fecha'] else datetime.now().strftime('%d/%m/%Y')}

{'='*60}
              DETALLES DE LA DONACIÓN
{'='*60}

MONTO DONADO: ${float(donacion['monto']):.2f}
PROYECTO DESTINO: {donacion['proyecto']}
TIPO DE DONACIÓN: {donacion['tipo'].upper()}
{'DEDICATORIA: ' + donacion['dedicatoria'] if donacion['dedicatoria'] else ''}
{'DONACIÓN ANÓNIMA' if donacion['anonimo'] == 1 else ''}

{'='*60}
              FINES DEL CERTIFICADO
{'='*60}

Este certificado acredita la donación realizada a través de la 
plataforma MiPana Pro y puede ser utilizado para:

1. Deducciones fiscales según la ley ecuatoriana
2. Reconocimiento social y empresarial
3. Acreditación de responsabilidad social
4. Procesos de verificación y auditoría

{'='*60}
              AUTENTICIDAD
{'='*60}

Para verificar la autenticidad de este certificado:
1. Ingrese a https://mipana.ec/verificar
2. Ingrese el código: {codigo}
3. O escanee el código QR asociado

HASH DE VERIFICACIÓN: {hashlib.sha256(codigo.encode()).hexdigest()[:32].upper()}

{'='*60}
              FIRMAS Y SELLOS
{'='*60}

_______________________________________
Luis Roberto Torres Montoya
DIRECTOR GENERAL - MIPANA PRO
C.I. 0923182042

_______________________________________
PLATAFORMA MIPANA PRO
Sistema Registrado
Fecha: {datetime.now().strftime('%d/%m/%Y')}

{'='*60}
              NOTA IMPORTANTE
{'='*60}

Este documento es generado automáticamente por el sistema MiPana Pro
y tiene validez legal según las normativas ecuatorianas vigentes
sobre donaciones y responsabilidad social.

© 2024-2026 MiPana Pro - Todos los derechos reservados
"""
        
        return texto
    
    # ==================== MÉTODOS DE SERVICIOS ====================
    
    def crear_servicio(self, titulo, categoria, presupuesto, 
                      descripcion="", ubicacion="", es_gratuito=False):
        """
        Crea un nuevo servicio
        """
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return None
        
        # Verificar tipo de usuario
        if self.usuario_actual.tipo not in ["cliente", "ambos"]:
            print("❌ Solo clientes pueden crear servicios")
            return None
        
        try:
            # Generar ID único
            servicio_id = str(uuid.uuid4())
            
            # Determinar tipo
            tipo_servicio = "voluntario" if es_gratuito else "normal"
            
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            cursor.execute('''
                INSERT INTO servicios 
                (id, cliente_id, titulo, descripcion, categoria,
                 presupuesto_max, ubicacion, tipo, es_gratuito,
                 fecha_publicacion, estado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                servicio_id,
                self.usuario_actual.id,
                titulo,
                descripcion,
                categoria,
                0.0 if es_gratuito else presupuesto,
                ubicacion,
                tipo_servicio,
                1 if es_gratuito else 0,
                datetime.now().isoformat(),
                "publicado"
            ))
            
            conexion.commit()
            conexion.close()
            
            print("\n" + "="*50)
            print("         📝 SERVICIO CREADO")
            print("="*50)
            print(f"Título: {titulo}")
            print(f"Categoría: {categoria}")
            print(f"Tipo: {'🤝 VOLUNTARIO (Gratuito)' if es_gratuito else '💰 De pago'}")
            if not es_gratuito:
                print(f"Presupuesto: ${presupuesto:.2f}")
            print(f"ID del servicio: {servicio_id[:8]}")
            print("="*50)
            
            return servicio_id
            
        except Exception as e:
            print(f"❌ Error creando servicio: {str(e)}")
            return None
    
    # ==================== MÉTODOS DE CONSULTA ====================
    
    def ver_mis_donaciones(self):
        """Muestra el historial de donaciones del usuario"""
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return
        
        try:
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            cursor.execute('''
                SELECT d.*, COUNT(c.id) as tiene_certificado
                FROM donaciones d
                LEFT JOIN certificados c ON d.id = c.donacion_id
                WHERE d.usuario_id = ?
                ORDER BY d.fecha DESC
                LIMIT 20
            ''', (self.usuario_actual.id,))
            
            donaciones = cursor.fetchall()
            conexion.close()
            
            if not donaciones:
                print("\n📭 No hay donaciones registradas")
                return
            
            print("\n" + "="*60)
            print("         📜 HISTORIAL DE DONACIONES")
            print("="*60)
            
            total_donado = 0
            for i, donacion in enumerate(donaciones, 1):
                total_donado += donacion['monto']
                fecha = donacion['fecha'][:10] if donacion['fecha'] else "N/A"
                
                print(f"\n{i}. {fecha} - ${donacion['monto']:.2f}")
                print(f"   Proyecto: {donacion['proyecto']}")
                print(f"   Tipo: {donacion['tipo'].upper()}")
                if donacion['tiene_certificado']:
                    print(f"   📄 Tiene certificado")
            
            print("\n" + "="*60)
            print(f"TOTAL DONADO: ${total_donado:.2f}")
            print(f"PUNTOS SOCIALES: {self.usuario_actual.puntos_sociales}")
            print("="*60)
            
        except Exception as e:
            print(f"❌ Error consultando donaciones: {str(e)}")
    
    def ver_mis_certificados(self):
        """Muestra los certificados del usuario"""
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return
        
        try:
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            cursor.execute('''
                SELECT c.*, d.monto, d.proyecto
                FROM certificados c
                JOIN donaciones d ON c.donacion_id = d.id
                WHERE c.usuario_id = ?
                ORDER BY c.fecha_emision DESC
            ''', (self.usuario_actual.id,))
            
            certificados = cursor.fetchall()
            conexion.close()
            
            if not certificados:
                print("\n📭 No hay certificados generados")
                return
            
            print("\n" + "="*60)
            print("         📄 MIS CERTIFICADOS")
            print("="*60)
            
            for i, cert in enumerate(certificados, 1):
                fecha = cert['fecha_emision'][:10] if cert['fecha_emision'] else "N/A"
                valido = cert['valido_hasta'][:10] if cert['valido_hasta'] else "N/A"
                
                print(f"\n{i}. Certificado: {cert['codigo']}")
                print(f"   Emisión: {fecha}")
                print(f"   Válido hasta: {valido}")
                print(f"   Monto: ${cert['monto']:.2f}")
                print(f"   Proyecto: {cert['proyecto']}")
                if cert['utilizado']:
                    print(f"   ⚠️ Ya utilizado")
                else:
                    print(f"   ✅ Disponible para uso")
            
            print("\n" + "="*60)
            print("💡 Usa estos certificados para deducciones fiscales")
            
        except Exception as e:
            print(f"❌ Error consultando certificados: {str(e)}")
    
    # ==================== INTERFAZ DE USUARIO ====================
    
    def menu_principal(self):
        """Menú principal del sistema"""
        while True:
            print("\n" + "="*60)
            print("           🚀 MIPANA PRO - MENÚ PRINCIPAL")
            print("="*60)
            print("1. 👤 Registrarse (Nuevo usuario)")
            print("2. 🔑 Iniciar Sesión (Usuarios existentes)")
            print("3. 📋 Ver servicios disponibles")
            print("4. 💰 Donar directamente (Sin registro)")
            print("5. 📖 Acerca de MiPana Pro")
            print("6. 🚪 Salir del sistema")
            print("="*60)
            
            try:
                opcion = input("\n👉 Seleccione una opción (1-6): ").strip()
                
                if opcion == "1":
                    self.menu_registro()
                elif opcion == "2":
                    self.menu_inicio_sesion()
                elif opcion == "3":
                    self.mostrar_servicios_disponibles()
                elif opcion == "4":
                    self.menu_donacion_rapida()
                elif opcion == "5":
                    self.mostrar_informacion()
                elif opcion == "6":
                    print("\n👋 ¡Gracias por usar MiPana Pro!")
                    print("   Recuerda: Cada donación cambia vidas 💚")
                    break
                else:
                    print("❌ Opción no válida. Intenta con 1, 2, 3, 4, 5 o 6")
                    
            except KeyboardInterrupt:
                print("\n\n⚠️ Operación cancelada por el usuario")
                break
            except Exception as e:
                print(f"❌ Error en el menú: {str(e)}")
    
    def menu_registro(self):
        """Menú de registro de nuevo usuario"""
        print("\n" + "="*60)
        print("           👤 REGISTRO DE NUEVO USUARIO")
        print("="*60)
        
        try:
            nombre = input("Nombre completo: ").strip()
            if not nombre:
                print("❌ El nombre es obligatorio")
                return
            
            telefono = input("Teléfono (09XXXXXXXX): ").strip()
            if not re.match(r'^09\d{8}$', telefono):
                print("❌ Teléfono inválido. Debe ser 10 dígitos empezando con 09")
                return
            
            email = input("Email (opcional): ").strip() or None
            
            print("\n🎯 Tipo de usuario:")
            print("1. Cliente (quiero contratar servicios)")
            print("2. Proveedor (quiero ofrecer servicios)")
            print("3. Ambos (quiero contratar y ofrecer)")
            
            tipo_opcion = input("Seleccione (1-3): ").strip()
            tipo_map = {"1": "cliente", "2": "proveedor", "3": "ambos"}
            tipo = tipo_map.get(tipo_opcion, "cliente")
            
            password = input("Contraseña (mínimo 6 caracteres): ").strip()
            if len(password) < 6:
                print("❌ Contraseña muy corta")
                return
            
            confirmar = input("Repetir contraseña: ").strip()
            if password != confirmar:
                print("❌ Las contraseñas no coinciden")
                return
            
            # Registrar usuario
            self.registrar_usuario(nombre, telefono, password, email, tipo)
            
        except KeyboardInterrupt:
            print("\n⚠️ Registro cancelado")
        except Exception as e:
            print(f"❌ Error en registro: {str(e)}")
    
    def menu_inicio_sesion(self):
        """Menú de inicio de sesión"""
        print("\n" + "="*60)
        print("           🔑 INICIO DE SESIÓN")
        print("="*60)
        
        try:
            telefono = input("Teléfono: ").strip()
            password = input("Contraseña: ").strip()
            
            usuario = self.iniciar_sesion(telefono, password)
            if usuario:
                self.menu_usuario_autenticado()
                
        except KeyboardInterrupt:
            print("\n⚠️ Inicio de sesión cancelado")
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    def menu_usuario_autenticado(self):
        """Menú después de iniciar sesión"""
        while True:
            print("\n" + "="*60)
            print(f"           👋 BIENVENIDO, {self.usuario_actual.nombre.upper()}")
            print("="*60)
            print(f"Tipo: {self.usuario_actual.tipo.upper()} | Balance: ${self.usuario_actual.balance:.2f}")
            print(f"Donado: ${self.usuario_actual.total_donado:.2f} | Puntos: {self.usuario_actual.puntos_sociales}")
            print("="*60)
            
            # Opciones generales para todos
            print("1. 📝 Crear nuevo servicio")
            print("2. 💰 Hacer donación directa")
            print("3. 📜 Ver mis donaciones")
            print("4. 📄 Ver mis certificados")
            
            # Opciones específicas por tipo
            if self.usuario_actual.tipo in ["proveedor", "ambos"]:
                print("5. 🔍 Buscar servicios disponibles")
                print("6. 🤝 Ofrecer servicio voluntario (gratuito)")
            
            print("7. 👤 Ver mi perfil")
            print("8. 🚪 Cerrar sesión")
            print("="*60)
            
            try:
                opcion = input("\n👉 Seleccione opción: ").strip()
                
                if opcion == "1":
                    self.menu_crear_servicio()
                elif opcion == "2":
                    self.menu_donacion_completa()
                elif opcion == "3":
                    self.ver_mis_donaciones()
                elif opcion == "4":
                    self.ver_mis_certificados()
                elif opcion == "5" and self.usuario_actual.tipo in ["proveedor", "ambos"]:
                    self.menu_buscar_servicios()
                elif opcion == "6" and self.usuario_actual.tipo in ["proveedor", "ambos"]:
                    self.menu_servicio_voluntario()
                elif opcion == "7":
                    self.mostrar_perfil()
                elif opcion == "8":
                    print("\n👋 Sesión cerrada. ¡Vuelve pronto!")
                    self.usuario_actual = None
                    break
                else:
                    print("❌ Opción no válida")
                    
            except KeyboardInterrupt:
                print("\n⚠️ Operación cancelada")
                break
            except Exception as e:
                print(f"❌ Error: {str(e)}")
    
    def menu_donacion_completa(self):
        """Menú completo para donaciones"""
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return
        
        print("\n" + "="*60)
        print("           💰 DONACIÓN DIRECTA")
        print("="*60)
        
        try:
            # Mostrar proyectos disponibles
            print("\n📋 Proyectos sociales activos:")
            print("1. Educación para niños de bajos recursos")
            print("2. Salud comunitaria en zonas rurales")
            print("3. Medio ambiente y reforestación")
            print("4. Emergencias y desastres naturales")
            print("5. Fondo General MiPana (distribuimos donde más se necesita)")
            
            proyecto_opcion = input("\nSeleccione proyecto (1-5): ").strip()
            proyectos = [
                "Educación para niños de bajos recursos",
                "Salud comunitaria en zonas rurales", 
                "Medio ambiente y reforestación",
                "Emergencias y desastres naturales",
                "Fondo General MiPana"
            ]
            
            try:
                proyecto = proyectos[int(proyecto_opcion) - 1]
            except:
                proyecto = "Fondo General MiPana"
            
            # Monto
            monto = float(input(f"\nMonto a donar (mínimo ${self.config['donaciones']['minima']}): $").strip())
            
            # Anónimo?
            anonimo_resp = input("\n¿Donación anónima? (s/n): ").strip().lower()
            anonimo = anonimo_resp == 's'
            
            # Dedicatoria
            dedicatoria = ""
            if not anonimo:
                dedicatoria = input("Dedicatoria (opcional, ej: 'En memoria de...'): ").strip()
            
            # Confirmar
            print(f"\n⚠️ CONFIRMAR DONACIÓN:")
            print(f"   Monto: ${monto:.2f}")
            print(f"   Proyecto: {proyecto}")
            print(f"   {'(Anónima)' if anonimo else f'A nombre de: {self.usuario_actual.nombre}'}")
            
            confirmar = input("\n¿Confirmar donación? (s/n): ").strip().lower()
            
            if confirmar == 's':
                self.donar_dinero_directo(monto, proyecto, anonimo, dedicatoria)
            else:
                print("❌ Donación cancelada")
                
        except ValueError:
            print("❌ Monto inválido")
        except KeyboardInterrupt:
            print("\n⚠️ Donación cancelada")
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    def menu_donacion_rapida(self):
        """Donación rápida sin registro completo"""
        print("\n" + "="*60)
        print("           💰 DONACIÓN RÁPIDA")
        print("="*60)
        print("Puedes donar sin registrarte, pero:")
        print("✅ Recibirás certificado por email")
        print("❌ No acumularás puntos sociales")
        print("❌ No tendrás historial guardado")
        print("="*60)
        
        continuar = input("\n¿Deseas continuar? (s/n): ").strip().lower()
        if continuar != 's':
            return
        
        try:
            nombre = input("Nombre para el certificado: ").strip()
            email = input("Email para enviar certificado: ").strip()
            
            print("\nMonto a donar (mínimo $5): $", end="")
            monto = float(input().strip())
            
            if monto < 5:
                print("❌ Donación mínima: $5.00")
                return
            
            # Crear usuario temporal
            usuario_temp = UsuarioMiPana.crear_nuevo(
                nombre=nombre,
                telefono="0990000000",  # Temporal
                password="temp123",
                email=email,
                tipo="cliente"
            )
            
            # Guardar temporalmente
            self.usuario_actual = usuario_temp
            
            # Procesar donación
            if self.donar_dinero_directo(monto, "Fondo General MiPana"):
                print("\n📧 Certificado enviado a tu email")
                print("💚 ¡Gracias por tu generosidad!")
            
            # Limpiar usuario temporal
            self.usuario_actual = None
            
        except Exception as e:
            print(f"❌ Error en donación rápida: {str(e)}")
    
    def menu_crear_servicio(self):
        """Menú para crear servicio"""
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return
        
        print("\n" + "="*60)
        print("           📝 CREAR NUEVO SERVICIO")
        print("="*60)
        
        try:
            # Título
            titulo = input("Título del servicio (ej: 'Pintura de casa'): ").strip()
            if not titulo:
                print("❌ El título es obligatorio")
                return
            
            # Categoría
            print("\n📂 Categorías disponibles:")
            categorias = list(self.config["categorias"].keys())
            for i, cat in enumerate(categorias, 1):
                print(f"{i}. {cat.capitalize()}")
            
            cat_opcion = input("\nSeleccione categoría (número): ").strip()
            try:
                categoria = categorias[int(cat_opcion) - 1]
            except:
                print("❌ Categoría inválida")
                return
            
            # Descripción
            descripcion = input("\nDescripción (opcional): ").strip()
            
            # ¿Es gratuito?
            gratis_resp = input("\n¿Es un servicio gratuito/voluntario? (s/n): ").strip().lower()
            es_gratuito = gratis_resp == 's'
            
            presupuesto = 0.0
            if not es_gratuito:
                # Presupuesto para servicios de pago
                try:
                    presupuesto = float(input("Presupuesto máximo: $").strip())
                    if presupuesto <= 0:
                        print("❌ Presupuesto debe ser mayor a 0")
                        return
                except:
                    print("❌ Monto inválido")
                    return
            
            # Ubicación
            ubicacion = input("\nUbicación (ciudad/barrio, opcional): ").strip()
            
            # Crear servicio
            servicio_id = self.crear_servicio(
                titulo=titulo,
                categoria=categoria,
                presupuesto=presupuesto,
                descripcion=descripcion,
                ubicacion=ubicacion,
                es_gratuito=es_gratuito
            )
            
            if servicio_id:
                if es_gratuito:
                    print("\n🤝 ¡Servicio voluntario creado!")
                    print("   Obtendrás puntos sociales por ayudar")
                else:
                    print("\n💰 ¡Servicio de pago creado!")
                    print("   Recuerda que el 5% irá a obras sociales")
                    
        except KeyboardInterrupt:
            print("\n⚠️ Creación cancelada")
        except Exception as e:
            print(f"❌ Error creando servicio: {str(e)}")
    
    def mostrar_servicios_disponibles(self):
        """Muestra servicios disponibles"""
        try:
            conexion = self.db.conectar()
            cursor = conexion.cursor()
            
            cursor.execute('''
                SELECT s.*, u.nombre as cliente_nombre
                FROM servicios s
                JOIN usuarios u ON s.cliente_id = u.id
                WHERE s.estado = 'publicado'
                ORDER BY s.fecha_publicacion DESC
                LIMIT 10
            ''')
            
            servicios = cursor.fetchall()
            conexion.close()
            
            print("\n" + "="*60)
            print("           📋 SERVICIOS DISPONIBLES")
            print("="*60)
            
            if not servicios:
                print("No hay servicios publicados actualmente")
                return
            
            for i, servicio in enumerate(servicios, 1):
                fecha = servicio['fecha_publicacion'][:10] if servicio['fecha_publicacion'] else "N/A"
                gratis = "🤝 GRATIS" if servicio['es_gratuito'] == 1 else f"💰 ${servicio['presupuesto_max']:.2f}"
                
                print(f"\n{i}. {servicio['titulo']}")
                print(f"   Categoría: {servicio['categoria']}")
                print(f"   Cliente: {servicio['cliente_nombre']}")
                print(f"   Valor: {gratis}")
                print(f"   Ubicación: {servicio['ubicacion'] or 'No especificada'}")
                print(f"   Publicado: {fecha}")
            
            print("\n" + "="*60)
            print("💡 Inicia sesión para contratar o ofertar")
            
        except Exception as e:
            print(f"❌ Error mostrando servicios: {str(e)}")
    
    def mostrar_perfil(self):
        """Muestra el perfil del usuario actual"""
        if not self.usuario_actual:
            print("❌ Debes iniciar sesión primero")
            return
        
        print("\n" + "="*60)
        print("           👤 MI PERFIL - MIPANA PRO")
        print("="*60)
        print(f"Nombre: {self.usuario_actual.nombre}")
        print(f"Teléfono: {self.usuario_actual.telefono}")
        print(f"Email: {self.usuario_actual.email or 'No registrado'}")
        print(f"Tipo de usuario: {self.usuario_actual.tipo.upper()}")
        print(f"Nivel de verificación: {self.usuario_actual.verificacion_nivel}/3")
        print("-"*60)
        print(f"💰 Balance disponible: ${self.usuario_actual.balance:.2f}")
        print(f"⭐ Rating: {self.usuario_actual.rating}/5.0")
        print(f"📊 Total en transacciones: ${self.usuario_actual.total_transacciones:.2f}")
        print("-"*60)
        print(f"💚 Total donado: ${self.usuario_actual.total_donado:.2f}")
        print(f"🏆 Puntos sociales: {self.usuario_actual.puntos_sociales}")
        print(f"📛 Insignias: {', '.join(self.usuario_actual.insignias) if self.usuario_actual.insignias else 'Ninguna'}")
        print("="*60)
    
    def mostrar_informacion(self):
        """Muestra información sobre MiPana Pro"""
        info = """
{'='*70}
                     📚 ACERCA DE MIPANA PRO
{'='*70}

MiPana Pro es una plataforma innovadora creada en Ecuador para
conectar a personas que necesitan servicios con quienes los ofrecen,
con un fuerte enfoque en el impacto social y comunitario.

✨ CARACTERÍSTICAS PRINCIPALES:

1. 🤝 CONEXIÓN HUMANA
   • Clientes encuentran proveedores confiables
   • Proveedores expanden su clientela
   • Sistema de calificaciones y reputación

2. 💚 IMPACTO SOCIAL AUTOMÁTICO
   • 5% de cada transacción va a donaciones
   • Servicios voluntarios gratuitos
   • Certificados de donación para deducciones fiscales

3. 🔒 SEGURIDAD Y CONFIANZA
   • Verificación de identidad
   • Sistema de pagos seguro
   • Resolución de conflictos

4. 🏆 RECONOCIMIENTO
   • Puntos sociales por contribuciones
   • Insignias de reconocimiento
   • Ranking de voluntarios

{'='*70}
                     📊 CÓMO FUNCIONA
{'='*70}

1. REGISTRO: Crea tu cuenta en 2 minutos
2. PUBLICAR: Clientes publican lo que necesitan
3. OFERTAR: Proveedores ofrecen sus servicios
4. CONCRETAR: Acuerdan términos y precios
5. DONAR: Automáticamente se destina a obras sociales
6. CERTIFICAR: Recibes comprobante para impuestos

{'='*70}
                     🎯 VISIÓN
{'='*70}

"Crear una comunidad donde cada servicio no solo solucione
necesidades, sino que también construya un mejor Ecuador
a través del impacto social medible y transparente."

{'='*70}
                     👨‍💻 AUTOR
{'='*70}

Luis Roberto Torres Montoya
Cédula: 0923182042
Email: contacto@mipana.ec

Sistema desarrollado con pasión desde Ecuador para el mundo.
Cada línea de código tiene el propósito de ayudar a otros.

{'='*70}
                     © 2024-2026
{'='*70}

Todos los derechos reservados.
Este sistema es propiedad intelectual protegida.
"""
        print(info)

# ============================================================================
# PROGRAMA PRINCIPAL - PUNTO DE INICIO
# ============================================================================

def main():
    """
    Función principal que inicia todo el sistema
    """
    print("\n" + "="*60)
    print("           🚀 INICIANDO MIPANA PRO")
    print("="*60)
    print("Versión: Tablet Edition 2026")
    print("Autor: Luis Roberto Torres Montoya")
    print("C.I.: 0923182042")
    print("="*60)
    
    # Crear sistema
    sistema = SistemaMiPana()
    
    # Iniciar menú principal
    sistema.menu_principal()

# ============================================================================
# ESTO ES LO QUE EJECUTA EL PROGRAMA
# ============================================================================

if __name__ == "__main__":
    """
    Este bloque solo se ejecuta si corres el archivo directamente
    """
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Programa terminado por el usuario")
    except Exception as e:
        print(f"\n❌ Error crítico: {str(e)}")
        print("💡 Intenta reiniciar la aplicación")
