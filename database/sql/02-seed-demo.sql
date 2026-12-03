-- victor aguilera: datos iniciales de prueba para la demo del sistema nuam (entorno listo para las pruebas de matias y el equipo)
-- se ejecuta despues de 01-schema.sql y no usa datos reales de personas

insert into core.corredoras (id, codigo_corredora, razon_social, rut, pais) values
  ('11111111-1111-1111-1111-111111111111', 'CORR-01', 'Corredora de Bolsa Demo S.A.', '76.000.001-1', 'CHL'),
  ('22222222-2222-2222-2222-222222222222', 'CORR-02', 'Inversiones Ejemplo Ltda.',    '76.000.002-2', 'CHL')
on conflict do nothing;

insert into core.roles (nombre, descripcion) values
  ('ADMIN_SISTEMA',      'administra corredoras, usuarios y seguridad'),
  ('OPERADOR_CORREDORA', 'carga y calcula calificaciones tributarias'),
  ('AUDITOR_TRIBUTARIO', 'consulta la trazabilidad en modo solo lectura')
on conflict do nothing;

-- usuarios demo (clave de prueba para todos: NuamDemo2025!)
insert into core.usuarios (id, corredora_id, rol_id, nombre_completo, correo, hash_password, mfa_habilitado) values
  ('aaaaaaaa-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', (select id from core.roles where nombre='OPERADOR_CORREDORA'), 'Operador de Prueba', 'operador@demo.test', 'pbkdf2_sha256:100000:nuam_salt_2025:iSJ1s+wJ6xjV8eJ0EEZNntV5YtYWTdz7nabs+RTXlok=', true),
  ('aaaaaaaa-0000-0000-0000-000000000002', '11111111-1111-1111-1111-111111111111', (select id from core.roles where nombre='AUDITOR_TRIBUTARIO'), 'Auditor de Prueba',  'auditor@demo.test',  'pbkdf2_sha256:100000:nuam_salt_2025:iSJ1s+wJ6xjV8eJ0EEZNntV5YtYWTdz7nabs+RTXlok=', true),
  ('aaaaaaaa-0000-0000-0000-000000000003', '22222222-2222-2222-2222-222222222222', (select id from core.roles where nombre='ADMIN_SISTEMA'),      'Admin de Prueba',    'admin@demo.test',    'pbkdf2_sha256:100000:nuam_salt_2025:iSJ1s+wJ6xjV8eJ0EEZNntV5YtYWTdz7nabs+RTXlok=', true)
on conflict do nothing;

-- instrumentos bursatiles de prueba
insert into core.instrumentos (nemo, razon_social_emisor, rut_emisor, mercado, tipo_sociedad) values
  ('ACME',      'Acme Inversiones S.A.',   '90.100.001-1', 'ACN', 'A'),
  ('BCOAND',    'Banco Andino S.A.',       '90.100.002-2', 'ACN', 'A'),
  ('CMPAND',    'Compania Andina S.A.',    '90.100.003-3', 'ACN', 'A'),
  ('COPALM',    'Copalm Industrial S.A.',  '90.100.004-4', 'ACN', 'A'),
  ('ENELSUR',   'Enel Sur Energia S.A.',   '90.100.005-5', 'ACN', 'A'),
  ('FALAND',    'Faland Retail S.A.',      '90.100.006-6', 'ACN', 'A'),
  ('LTAM',      'Latam Airlines S.A.',     '90.100.007-7', 'ACN', 'A'),
  ('COPEC',     'Empresas Copec S.A.',     '90.100.008-8', 'ACN', 'A'),
  ('CHILE',     'Banco de Chile',          '90.100.009-9', 'ACN', 'A'),
  ('EMPRESA-A', 'Empresa Ficticia A S.A.', '90.000.001-1', 'ACN', 'A'),
  ('EMPRESA-B', 'Empresa Ficticia B S.A.', '90.000.002-2', 'ACN', 'A'),
  ('EMPRESA-C', 'Empresa Ficticia C S.A.', '90.000.003-3', 'ACN', 'C')
on conflict do nothing;

-- eventos de capital iniciales
insert into tributario.eventos_capital (id, instrumento_id, ejercicio_tributario, secuencia_evento, numero_dividendo, fecha_pago, descripcion_evento, valor_historico) values
  ('eeeeeeee-0000-0000-0000-000000000001', (select id from core.instrumentos where nemo='ACME'),    2025, 133947, 1, '2025-04-01', 'DIVIDENDO US$ 1,54',       1.5400),
  ('eeeeeeee-0000-0000-0000-000000000002', (select id from core.instrumentos where nemo='BCOAND'),  2025, 135010, 1, '2025-03-06', 'DIVIDENDO US$ 0,304188',   0.3042),
  ('eeeeeeee-0000-0000-0000-000000000003', (select id from core.instrumentos where nemo='CMPAND'),  2025, 134636, 1, '2025-03-31', 'DIVIDENDO US$ 0,4',        0.4000),
  ('eeeeeeee-0000-0000-0000-000000000004', (select id from core.instrumentos where nemo='COPALM'),  2025, 132575, 1, '2025-03-07', 'DIVIDENDO INF US$ 2,38',   2.3800),
  ('eeeeeeee-0000-0000-0000-000000000005', (select id from core.instrumentos where nemo='ENELSUR'), 2025, 136086, 1, '2025-05-09', 'DIVIDENDO US$ 0,82',       0.8200),
  ('eeeeeeee-0000-0000-0000-000000000006', (select id from core.instrumentos where nemo='LTAM'),    2025, 100000809, 1, '2025-01-02', 'LTAM ACC 1X1',          1.0000)
on conflict do nothing;

-- calificaciones tributarias iniciales
insert into tributario.calificaciones_cabecera (id, corredora_id, evento_id, tipo_certificado, origen_datos, estado, usuario_registro_id) values
  ('cccccccc-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000001', 'CERT_70', 'INGRESO_MANUAL',   'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001'),
  ('cccccccc-0000-0000-0000-000000000002', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000002', 'CERT_70', 'CARGA_MASIVA_CSV', 'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001'),
  ('cccccccc-0000-0000-0000-000000000003', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000003', 'CERT_70', 'API_REST',         'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001'),
  ('cccccccc-0000-0000-0000-000000000004', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000004', 'CERT_44', 'INGRESO_MANUAL',   'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001'),
  ('cccccccc-0000-0000-0000-000000000005', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000005', 'CERT_70', 'API_REST',         'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001'),
  ('cccccccc-0000-0000-0000-000000000006', '11111111-1111-1111-1111-111111111111', 'eeeeeeee-0000-0000-0000-000000000006', 'CERT_70', 'INGRESO_MANUAL',   'ACTIVA', 'aaaaaaaa-0000-0000-0000-000000000001')
on conflict do nothing;

-- factores de prueba con suma menor o igual a 1
insert into tributario.factores_mensuales (id, calificacion_id, factor_08, factor_09, factor_11, factor_13, factor_19, factor_34) values
  ('ffffffff-0000-0000-0000-000000000001', 'cccccccc-0000-0000-0000-000000000001', 0.35000000, 0.25000000, 0.20000000, 0.15000000, 0.05000000, 0.01200000),
  ('ffffffff-0000-0000-0000-000000000002', 'cccccccc-0000-0000-0000-000000000002', 0.50000000, 0.30000000, 0.10000000, 0.05000000, 0.05000000, 0.00800000),
  ('ffffffff-0000-0000-0000-000000000003', 'cccccccc-0000-0000-0000-000000000003', 0.60000000, 0.20000000, 0.10000000, 0.10000000, 0.00000000, 0.00000000),
  ('ffffffff-0000-0000-0000-000000000004', 'cccccccc-0000-0000-0000-000000000004', 0.40000000, 0.20000000, 0.20000000, 0.10000000, 0.10000000, 0.01000000),
  ('ffffffff-0000-0000-0000-000000000005', 'cccccccc-0000-0000-0000-000000000005', 0.70000000, 0.10000000, 0.10000000, 0.05000000, 0.05000000, 0.00500000),
  ('ffffffff-0000-0000-0000-000000000006', 'cccccccc-0000-0000-0000-000000000006', 0.25000000, 0.25000000, 0.25000000, 0.15000000, 0.10000000, 0.00000000)
on conflict do nothing;

-- registros iniciales de auditoria
insert into auditoria.trazabilidad (corredora_id, usuario_id, tabla_afectada, registro_id, operacion, valor_anterior, valor_nuevo, direccion_ip, user_agent) values
  ('11111111-1111-1111-1111-111111111111', 'aaaaaaaa-0000-0000-0000-000000000001', 'tributario.calificaciones_cabecera', 'cccccccc-0000-0000-0000-000000000001', 'INSERT', null, '{"estado": "ACTIVA", "tipo_certificado": "CERT_70", "origen": "INGRESO_MANUAL"}'::jsonb, '127.0.0.1', 'seed-inicial'),
  ('11111111-1111-1111-1111-111111111111', 'aaaaaaaa-0000-0000-0000-000000000001', 'tributario.calificaciones_cabecera', 'cccccccc-0000-0000-0000-000000000002', 'INSERT', null, '{"estado": "ACTIVA", "tipo_certificado": "CERT_70", "origen": "CARGA_MASIVA_CSV"}'::jsonb, '127.0.0.1', 'seed-inicial');
