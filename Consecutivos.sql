-- Script para insertar consecutivos iniciales en la tabla ConfigConsecutivo
-- Para el año actual (2025), con valor inicial 1, y suponiendo Id_PersonaConfigura = 1 (superusuario)

INSERT INTO public."ConfigConsecutivo" 
(
    "consecutivoInicial", 
    "anioConsecutivo", 
    "prefijoConsecutivo", 
    "consecutivoActual", 
    "fechaConfiguracion", 
    "Id_PersonaConfigura", 
    "cantidadDigitos"
) 
VALUES
-- Reporte Acuerdos de Pago por Fecha
(1, 2025, 'REP_AP_FEC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Liquidación Cuota de Fomento
(1, 2025, 'LIQ_CF_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Paz y Salvo (diferentes tipos)
(1, 2025, 'PZ_PR_', 1, CURRENT_TIMESTAMP, 1, 6),
(1, 2025, 'PZ_T_', 1, CURRENT_TIMESTAMP, 1, 6),
(1, 2025, 'PZ_VN_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Cuota de Fomento Personalizado por Recaudador
(1, 2025, 'CF_PER_REC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Libro de Compras por Fecha
(1, 2025, 'LIB_COM_FEC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Reporte Pagos en Línea
(1, 2025, 'REP_PAG_LIN_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Notificación Acuerdos
(1, 2025, 'NOT_AC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Consulta Pagos Cuota de Fomento
(1, 2025, 'CON_PAG_CF_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Producción Regional por Departamento/Municipio
(1, 2025, 'PRO_REG_DEP_MUN_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Cuota de Fomento Registro
(1, 2025, 'CF_REG_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Acuerdos
(1, 2025, 'AC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Recaudador Persona Interna
(1, 2025, 'REC_PER_INT_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Reporte SICEX Exportación
(1, 2025, 'REP_SIC_EXP_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Reporte SICEX Importación
(1, 2025, 'REP_SIC_IMP_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Notificación Acuerdos Persona Jurídica
(1, 2025, 'NOT_AC_PJ_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Recibo Oficial Pago Acuerdo Cuota de Fomento
(1, 2025, 'REC_OF_PA_CF_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Notificación Acuerdos Persona Natural
(1, 2025, 'NOT_AC_PN_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Cuota de Fomento General
(1, 2025, 'CF', 1, CURRENT_TIMESTAMP, 1, 6),

-- Liquidación Acuerdos
(1, 2025, 'LIQ_AC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Compras Pagadas
(1, 2025, 'COM_PAG_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Cartera
(1, 2025, 'CAR_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Acción Envío Mensaje
(1, 2025, 'ACC_ENV_MSJ_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Acción Cartera Persuasiva
(1, 2025, 'ACC_CAR_PERS_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Acción Envío Oficio
(1, 2025, 'ACC_ENV_OF_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Constancia Acuerdo
(1, 2025, 'CONS_AC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Precio Nacional de Cacao
(1, 2025, 'PRE_NAC_CAC_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Consulta Pagos CF Periodo/Datos
(1, 2025, 'CON_PAG_CF_PER_DAT_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Acuerdo de Pago Periodo/Datos
(1, 2025, 'AP_PER_DAT_', 1, CURRENT_TIMESTAMP, 1, 6),

-- Libro de Compras por Recaudador
(1, 2025, 'LIB_COM_REC_', 1, CURRENT_TIMESTAMP, 1, 6)

-- Opcional: Para evitar duplicados si ya existen algunos consecutivos
ON CONFLICT ("prefijoConsecutivo", "anioConsecutivo") DO NOTHING;