# C03 — Sabir–Lock–Wardle: cubierta cilíndrica con bifurcación

**Primera versión de trabajo.** Implementación y valores por validar con Code_Aster 18.1.8.
No se presenta todavía como resultado *Benchmarked* ni *Verified*.

Este ejemplo tiene finalidad docente y de investigación. Reproduce el problema
clásico de Sabir y Lock, tabulado en Sze, Liu y Lo (2004), sección 3.8 y tabla 9.
Wardle (2006) mostró que el recorrido simétrico tradicional no captura la
bifurcación asimétrica de la cubierta completa.

## Referencias y dos geometrías

- Sze, Liu y Lo (2004), *Popular benchmark problems for geometric nonlinear
  analysis of shells*, Finite Elements in Analysis and Design, 40, 1551–1569.
- Wardle (2006), *The Incorrect Benchmark Shell Buckling Solution*,
  AIAA 2006-2028.
- Sabir y Lock (1972/1973), formulación original del problema.

| Magnitud | Referencia |
| --- | --- |
| Radio | 2.540 m |
| Longitud axial de la cubierta completa | 0.508 m |
| Semiabertura | 0.100 rad |
| Espesor | 0.00635 m |
| E | 3102.75 MN/m² |
| nu | 0.30 |
| Carga transversal | Puntual en el centro; hacia abajo |

La geometría se define mediante X axial, Y transversal y Z vertical:
Y=R*sin(theta), Z=R*(cos(theta)-cos(beta)). La sección longitudinal central
tiene una flecha aproximada de 12.7 mm.

- **quarter:** X de 0 a L/2; theta de 0 a beta. Se agregan dos planos de
  simetría y se aplica P/4 al nodo central, que es un vértice del cuarto.
  La fuerza reportada es la equivalente de la cubierta completa, P.
- **full:** X de -L/2 a +L/2; theta de -beta a +beta. No se imponen
  simetrías de deformación y se aplica P al centro.

En ambos modelos los bordes rectos de theta extremo reproducen la
articulación descrita por Wardle: DX=DY=DZ=DRY=DRZ=0 y DRX libre.
Los bordes curvos axialmente libres no están apoyados. En el cuarto se
imponen las condiciones de simetría cinemática correspondientes a X=0
y Y=0. Es indispensable revisar estas condiciones y el sentido de
los ejes en las primeras corridas.

## Etapas

1. **LA/LBA (solo full):** MECA_STATIQUE, RIGI_MECA, RIGI_GEOM,
   INFO_MODE y CALC_MODES. Exporta el conjunto de modos positivos.
   Los modos de LBA se usan para definir la imperfección; NO determinan
   automáticamente el punto de bifurcación en la trayectoria no lineal.
2. **Imperfection (solo full):** selecciona `positive_mode` según el CSV
   LBA, lo convierte al orden modal MED y escala el máximo vectorial
   de desplazamientos a `abs(amplitude_over_t)*t`. Guarda malla modificada
   y resumen con amplitud efectiva; admite signo positivo o negativo.
3. **GNIA-Riks:** STAT_NON_LINE con comportamiento ELAS/GROT_GDEP,
   pilotaje LONG_ARC y pasos AUTO o FIXED. No existe ningún criterio KC,
   corte de estabilidad o supervisor externo.
4. **Diagnóstico opcional:** con `eigenvalues.enabled=true` se ejecuta
   CRIT_STAB cada `interval` incrementos y se exporta la tabla nativa.
   El cálculo no se detiene por INSTABILITE. La tangente se simetriza
   explícitamente al activar este diagnóstico.

## Pilotaje y alcance de la primera versión

Se utiliza PILOTAGE/LONG_ARC sobre `PILOT_NODES`, que incluye todos
los nodos con grados de libertad activos de los elementos QUAD9,
pero excluye los centros internos (nodo 9) sin desplazamientos pilotables.
`include_rotations=false` selecciona DX,DY,DZ y
`include_rotations=true` agrega DRX,DRY,DRZ.

**Advertencia sobre los giros:** en Code_Aster, COEF_MULT escala el pilotaje
en conjunto; NOM_CMP no dispone de un coeficiente dimensional separado
para cada rotación. La opción con giros usa directamente los GDL
rotacionales nativos, expresados en radianes, y NO representa todavía
la métrica ponderada con una longitud característica.
`characteristic_length_m` se reserva para el análisis dimensional
del seguimiento; no se utiliza para modificar LONG_ARC.
Comparar resultados con y sin giros exige tener presente esta distinción.

El parámetro `Arco_m=(INST-INST_0)/COEF_MULT` se interpreta
según la métrica de pilotaje seleccionada; no es longitud física
recorrida por un nodo ni longitud del trazado P-wc. Su valor depende
de los nodos/DOF pilotados y puede variar con el refinamiento de malla.

En el avance **AUTO**, Code_Aster adapta los incrementos entre
`paso_min_m` y `paso_max_m` a partir de `paso_inicial_m`.
Con **FIXED** construimos incrementos nominales equidistantes en
el recorrido indicado por `arco_total_m` (el paso efectivo es
arco_total/ceil(arco_total/paso_fijo)); una falla de convergencia
puede generar subdivisiones adicionales. No hay paso de control
por espesor ni etapas de supervisión.

## Comprobación geométrica previa (sin solver)

```bash
python3 check_mesh.py
```

El script comprueba las mallas FULL y QUARTER de ambas discretizaciones,
la existencia de un nodo central pilotable, las simetrías de grupos y que
los centros internos QUAD9 no integren el conjunto de pilotaje.
No sustituye la ejecución y verificación mecánica en Code_Aster.

## Ejecución

Desde este directorio en WSL, con Code_Aster 18.1.8 y el
entorno micromamba `aster-mpi` activado:

```bash
# Reproduce la rama simétrica sin imperfecciones.
python3 run.py --model quarter --stage riks --mesh-index 1

# Prepara y resuelve LA/LBA, imperfección y ambas GNIA del modelo completo.
python3 run.py --model full --stage all --mesh-index 1

# Recalcula solo un análisis de la cubierta completa.
python3 run.py --model full --stage riks --mesh-index 1
python3 run.py --model full --stage riks --imperfect --mesh-index 1

# Genera las entradas de LBA sin ejecutar Code_Aster.
python3 run.py --model full --stage lba --mesh-index 2 --prepare-only
```

La configuración es **un solo archivo**: `parameters.json`, con
convención MN–m. No se necesitan ni la planilla de Viento ni sus
supervisores. Los valores actuales de paso/arco son parámetros
iniciales **no calibrados** para el pilotaje distribuido.

## Figuras de posproceso (sin solver)

Con CSV de Riks ya disponibles, ejecutar:

```bash
python3 plot_results.py --mesh-index 1
```

Se generan dos figuras SVG editables, carga equivalente en MN frente al
desplazamiento central y frente al parámetro de arco (ambos en m).
Se superponen únicamente las corridas que existan; no se interpola ni se
modifica ningún resultado numérico.

## Resultados locales

Cada etapa conserva sus propios resultados, sin borrar otras etapas:

```text
results/
  quarter/M01/riks_perfect/
  full/M01/lba/
  full/M01/imperfection/
  full/M01/riks_perfect/
  full/M01/riks_imperfect/
```

Al relanzar una etapa se sustituye solo su carpeta. Los resultados
quedan excluidos de Git, como en C01/C02.

- `C03_LBA_modes.csv` y `C03_LBA.med`: factores LBA y modos.
- `C03_Imperfect.mail`, `C03_Imperfect.med`,
  `C03_Imperfection.json`: geometría imperfecta y escala modal.
- `C03_Riks_trajectory.csv`: todos los estados archivados,
  `PseudoTime`, `Delta_Arco_m`, `Arco_m`, `Arco_t`,
  `LPF`, `P_MN`, desplazamiento central `wc_m`, `wc_t`
  y desplazamiento del borde curvo libre `wb_m`, `wb_t`.
  En ambos, el desplazamiento positivo va en la dirección de la carga.
- `C03_Riks.med`: deformadas en los órdenes de la trayectoria.
- `C03_Riks_eigenvalues.csv`, solo si el espectro está habilitado:
  columnas nativas de la tabla `ANALYSE_MODALE`.

Comparaciones de referencia indicativas: Sze proporciona pares numéricos
para la solución simétrica (tabla 9). Wardle informa aproximadamente
510 N para la bifurcación asimétrica, 520 N para el máximo de la rama
bifurcada y 580 N para el máximo de la rama simétrica. NO deben
confundirse los LBA iniciales con el autovalor tangente de bifurcación.

## Limitaciones y validación pendiente

Esta versión se revisó estáticamente, pero no se ejecutó con Code_Aster
en el entorno de preparación. Se requieren ensayos de malla, comprobación
de reacciones y restricciones, identificación gráfica de los modos,
comparación de P-wc con la tabla 9 de Sze, examen del espectro tangente
y comparación con las curvas de Wardle. En especial, la malla y la
normalización del arco requieren estudio de refinamiento. No se
atribuirá estado *Benchmarked* hasta documentar corridas reales.
