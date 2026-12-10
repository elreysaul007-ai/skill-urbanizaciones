;;; urb_tools.lsp - Herramientas de lotizacion para AutoCAD (estilo del proyectista, Arbieto)
;;; Propias: reemplazan a los LISP de COFOPRI del video "Trazado y lotizacion usando LISP".
;;; Cargar: (load "C:/Users/<tu_usuario>/.claude/skills/urbanizaciones/scripts/urb_tools.lsp")
;;;
;;; Comandos:
;;;   MODLOTE     dibuja una manzana modulo (2 filas de lotes) para copiar/ALIGN al terreno
;;;   NUMLOTES    numera los lotes que vas picando en orden: "Lote n" (rojo) y "Sup.= x m2" (verde),
;;;               y pone el codigo de la manzana (M-1 o A) dentro de un circulo en el centro
;;;   CUADROMZ    cuadro de superficies de una manzana (pica el contorno de la manzana)
;;;   CUADROCOORD planilla LADO / RUMBO / DISTANCIA / VERTICE / ESTE / NORTE de un perimetro
;;; Todo en metros, coordenadas UTM. Capas: LOTES, TXT_LOTE, TXT_SUP, TXT_MANZANA, CUADROS, VERTICES.

(vl-load-com)

(defun urb:capa (n col)
  (if (not (tblsearch "LAYER" n))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 n) '(70 . 0) (cons 62 col) '(6 . "Continuous"))))
  n)

(defun urb:f2 (v / dz r)
  ;; numero con 2 decimales siempre (300.00), sin depender de DIMZIN
  (setq dz (getvar "DIMZIN")) (setvar "DIMZIN" 0)
  (setq r (rtos v 2 2)) (setvar "DIMZIN" dz) r)

(defun urb:txt (s p h ang capa / )
  (entmake (list '(0 . "TEXT") (cons 8 capa) (cons 10 p) (cons 11 p) (cons 40 h)
                 (cons 1 s) (cons 50 ang) '(72 . 1) '(73 . 2))))

(defun urb:linea (a b capa)
  (entmake (list '(0 . "LINE") (cons 8 capa) (cons 10 a) (cons 11 b))))

(defun urb:pts (e / o c l)
  (setq o (vlax-ename->vla-object e)
        c (vlax-get o 'Coordinates))
  (while c (setq l (cons (list (car c) (cadr c)) l) c (cddr c)))
  (reverse l))

(defun urb:centro (pts / n sx sy)
  (setq n (length pts) sx 0.0 sy 0.0)
  (foreach p pts (setq sx (+ sx (car p)) sy (+ sy (cadr p))))
  (list (/ sx n) (/ sy n)))

(defun urb:lado-largo (pts / best d i a b ang)
  ;; angulo del lado mas largo, legible (entre -90 y 90 grados)
  (setq best 0.0 i 0)
  (repeat (length pts)
    (setq a (nth i pts) b (nth (rem (1+ i) (length pts)) pts) d (distance a b))
    (if (> d best) (setq best d ang (angle a b)))
    (setq i (1+ i)))
  (if (and (> ang (/ pi 2)) (<= ang (* 1.5 pi))) (setq ang (- ang pi)))
  ang)

;;; ------------------------------------------------------------------ MODLOTE
(defun c:MODLOTE (/ fr fo n via p0 i x)
  (urb:capa "LOTES" 8)
  (setq fr  (cond ((getreal "\nFrente del lote <12>: ")) (12.0))
        fo  (cond ((getreal "\nFondo del lote <25>: ")) (25.0))
        n   (cond ((getint  "\nLotes por fila <8>: ")) (8))
        p0  (getpoint "\nEsquina inferior izquierda de la manzana: "))
  (setq i 0)
  (repeat n
    (setq x (+ (car p0) (* i fr)))
    (foreach y0 (list (cadr p0) (+ (cadr p0) fo))
      (entmake (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") '(8 . "LOTES") '(100 . "AcDbPolyline")
                     '(90 . 4) '(70 . 1)
                     (list 10 x y0) (list 10 (+ x fr) y0) (list 10 (+ x fr) (+ y0 fo)) (list 10 x (+ y0 fo)))))
    (setq i (1+ i)))
  (princ (strcat "\nManzana modulo " (rtos (* n fr) 2 2) " x " (rtos (* 2 fo) 2 2)
                 " m. Copiala dejando la calle (9 m) y llevala al terreno con ALIGN (AL)."))
  (princ))

;;; ------------------------------------------------------------------ NUMLOTES
(defun urb:dentro (p pts / n i j xi yi xj yj in)
  ;; punto en poligono (ray casting)
  (setq n (length pts) i 0 j (1- n) in nil)
  (repeat n
    (setq xi (car (nth i pts)) yi (cadr (nth i pts)) xj (car (nth j pts)) yj (cadr (nth j pts)))
    (if (and (/= (> yi (cadr p)) (> yj (cadr p)))
             (< (car p) (+ xi (/ (* (- xj xi) (- (cadr p) yi)) (- yj yi)))))
      (setq in (not in)))
    (setq j i i (1+ i)))
  in)

(defun urb:lotes-dibujo (/ ss i l)
  ;; polilineas cerradas de la capa LOTES (si no hay, todas las cerradas)
  (setq ss (ssget "_X" '((0 . "LWPOLYLINE") (8 . "LOTES") (70 . 1))))
  (if (not ss) (setq ss (ssget "_X" '((0 . "LWPOLYLINE") (70 . 1)))))
  (setq i 0)
  (if ss (repeat (sslength ss) (setq l (cons (ssname ss i) l) i (1+ i))))
  l)

(defun urb:lote-en (p lista / r)
  (foreach e lista (if (and (not r) (urb:dentro p (urb:pts e))) (setq r e)))
  r)

(defun urb:rotular (e k h / pts c ang area)
  (setq pts (urb:pts e) c (urb:centro pts) ang (urb:lado-largo pts)
        area (vla-get-area (vlax-ename->vla-object e)))
  (urb:txt (strcat "Lote " (itoa k)) (polar c (+ ang (/ pi 2)) (* h 0.8)) h ang "TXT_LOTE")
  (urb:txt (strcat "Sup.= " (urb:f2 area) " m2") (polar c (- ang (/ pi 2)) (* h 0.8)) (* h 0.8) ang "TXT_SUP")
  pts)

(defun urb:orden-auto (ents / c0 th datos cs ym sur nor)
  ;; regla del proyectista: fila "sur" de este a oeste, luego fila "norte" de oeste a este,
  ;; en el sistema de la manzana (eje X = largo de la manzana = perpendicular al fondo de los lotes)
  (setq th (+ (urb:lado-largo (urb:pts (car ents))) (/ pi 2)))
  (if (> th (+ (/ pi 2) 1e-6)) (setq th (- th pi)))  ; eje X de la manzana siempre hacia el este
  (setq datos (mapcar '(lambda (e / c) (setq c (urb:centro (urb:pts e)))
                         (list e (+ (* (car c) (cos th)) (* (cadr c) (sin th)))
                                 (- (* (cadr c) (cos th)) (* (car c) (sin th)))))
                      ents))
  (setq ym (/ (apply '+ (mapcar 'caddr datos)) (length datos)))
  (foreach d datos (if (< (caddr d) ym) (setq sur (cons d sur)) (setq nor (cons d nor))))
  (append (mapcar 'car (vl-sort sur '(lambda (a b) (> (cadr a) (cadr b)))))
          (mapcar 'car (vl-sort nor '(lambda (a b) (< (cadr a) (cadr b)))))))

(defun c:NUMLOTES (/ h mz k e p ss i ents lista todos circ cm modo)
  (urb:capa "TXT_LOTE" 1) (urb:capa "TXT_SUP" 3) (urb:capa "TXT_MANZANA" 5)
  (setq h    (cond ((getreal "\nAltura de texto <1.2>: ")) (1.2))
        mz   (getstring "\nCodigo de manzana (M-1, A...): ")
        k    (cond ((getint "\nPrimer numero de lote <1>: ")) (1))
        circ (/= (strcase (getstring "\nManzana dentro de circulo? [Si/No] <Si>: ")) "N")
        modo (strcase (getstring "\nOrden [Auto/Manual] <Auto>: ")))
  (if (= modo "M")
    (progn
      (setq lista (urb:lotes-dibujo))
      (princ "\nHaz clic DENTRO de cada lote, en orden (ENTER para terminar)...")
      (while (setq p (getpoint (strcat "\nLote " (itoa k) ": ")))
        (if (setq e (urb:lote-en p lista))
          (setq todos (append todos (urb:rotular e k h)) k (1+ k))
          (princ " -> no hay un lote cerrado en ese punto."))))
    (progn
      (princ "\nSelecciona los lotes de la manzana: ")
      (if (setq ss (ssget '((0 . "LWPOLYLINE") (70 . 1))))
        (progn
          (setq i 0)
          (repeat (sslength ss) (setq ents (cons (ssname ss i) ents) i (1+ i)))
          (foreach e (urb:orden-auto ents)
            (setq todos (append todos (urb:rotular e k h)) k (1+ k)))))))
  (if (and todos (/= mz ""))
    (progn
      (setq cm (urb:centro todos))
      (urb:txt mz cm (* h 3.0) 0.0 "TXT_MANZANA")
      (if circ (entmake (list '(0 . "CIRCLE") '(8 . "TXT_MANZANA") (cons 10 cm)
                              (cons 40 (* h 3.0 (max 1.2 (* 0.45 (strlen mz))))))))))
  (princ))

;;; ------------------------------------------------------------------ CUADROMZ
(defun urb:num-lote (s)
  (if (wcmatch (strcase s) "LOTE *") (atoi (substr s 6)) nil))

(defun urb:num-sup (s / i)
  ;; "Sup.= 300.00 m2" -> 300.0
  (if (setq i (vl-string-search "=" s)) (atof (substr s (+ i 2))) nil))

(defun c:CUADROMZ (/ e tit h p0)
  (setq e (car (entsel "\nPica el contorno de la manzana (polilinea cerrada): ")))
  (if (not e) (progn (princ "\nNada seleccionado.") (exit)))
  (setq tit (getstring T "\nTitulo del cuadro (p. ej. M-1): ")
        h   (cond ((getreal "\nAltura de texto <1.6>: ")) (1.6))
        p0  (getpoint "\nEsquina superior izquierda del cuadro: "))
  (urb:cuadro-mz (urb:pts e) tit h p0)
  (princ))

(defun urb:cuadro-mz (pts tit h p0 / ssl sss i lotes d n tot fh y fila)
  ;; pts = contorno de la manzana. Lee los "Lote n" y "Sup.= x m2" de adentro (sin duplicados).
  (vla-ZoomExtents (vlax-get-acad-object))  ; ssget _WP solo ve lo que esta en pantalla
  (setq ssl (ssget "_WP" pts '((0 . "TEXT") (8 . "TXT_LOTE")))
        sss (ssget "_WP" pts '((0 . "TEXT") (8 . "TXT_SUP"))))
  (if (not ssl) (progn (princ "\nNo hay textos 'Lote n' (capa TXT_LOTE) dentro. Usa NUMLOTES primero.") (exit)))
  (setq lotes nil)
  ;; emparejar cada "Lote n" con el texto de superficie mas cercano; sin duplicados
  (setq i 0)
  (repeat (sslength ssl)
    (setq d (entget (ssname ssl i)) n (urb:num-lote (cdr (assoc 1 d))))
    (if (and n (not (assoc n lotes)))
      (setq lotes (cons (list n (cdr (assoc 11 d)) 0.0) lotes)))
    (setq i (1+ i)))
  (if sss
    (setq lotes
      (mapcar '(lambda (l / j best bd dd ent)
                 (setq j 0 bd 1e99 best 0.0)
                 (repeat (sslength sss)
                   (setq ent (entget (ssname sss j)) dd (distance (cadr l) (cdr (assoc 11 ent))))
                   (if (< dd bd) (setq bd dd best (urb:num-sup (cdr (assoc 1 ent)))))
                   (setq j (1+ j)))
                 (list (car l) (cadr l) best))
              lotes)))
  (setq lotes (vl-sort lotes '(lambda (a b) (< (car a) (car b)))))
  (urb:capa "CUADROS" 7)
  (setq fh (* h 1.9) y (cadr p0) tot 0.0)
  (urb:txt tit (list (+ (car p0) (* h 10)) (+ y (* fh 0.6))) (* h 1.3) 0.0 "CUADROS")
  (foreach fila (append (list (list "Lote" "Superf m2"))
                        (mapcar '(lambda (l) (setq tot (+ tot (caddr l))) (list (itoa (car l)) (urb:f2 (caddr l)))) lotes)
                        (list (list "Total" (urb:f2 tot))))
    (urb:linea (list (car p0) y) (list (+ (car p0) (* h 20)) y) "CUADROS")
    (urb:txt (car fila)  (list (+ (car p0) (* h 3.75)) (- y (/ fh 2))) h 0.0 "CUADROS")
    (urb:txt (cadr fila) (list (+ (car p0) (* h 13.75)) (- y (/ fh 2))) h 0.0 "CUADROS")
    (setq y (- y fh)))
  (urb:linea (list (car p0) y) (list (+ (car p0) (* h 20)) y) "CUADROS")
  (foreach x (list 0 (* h 7.5) (* h 20))
    (urb:linea (list (+ (car p0) x) (cadr p0)) (list (+ (car p0) x) y) "CUADROS"))
  (princ (strcat "\n" (itoa (length lotes)) " lotes, total " (urb:f2 tot) " m2."))
  (list (length lotes) tot))

;;; ------------------------------------------------------------------ CUADROCOORD
(defun urb:rumbo (a b / az q1 q2 g m s ang)
  (setq az (- (/ pi 2) (angle a b)))
  (while (< az 0) (setq az (+ az (* 2 pi))))
  (setq az (* az (/ 180.0 pi)))
  (cond ((<= az 90)  (setq q1 "N" q2 "E" ang az))
        ((<= az 180) (setq q1 "S" q2 "E" ang (- 180 az)))
        ((<= az 270) (setq q1 "S" q2 "W" ang (- az 180)))
        (T           (setq q1 "N" q2 "W" ang (- 360 az))))
  (setq g (fix ang) m (fix (* (- ang g) 60)) s (* (- (* (- ang g) 60) m) 60))
  (strcat q1 " " (if (< g 10) "0" "") (itoa g) "%%d" (if (< m 10) "0" "") (itoa m) "'"
          (if (< s 10) "0" "") (urb:f2 s) "\" " q2))

(defun c:CUADROCOORD (/ e pts ini hor h p0)
  (setq e (car (entsel "\nPica el perimetro (polilinea cerrada): ")))
  (if (not e) (exit))
  (setq pts (urb:pts e)
        ini (cond ((getint (strcat "\nVertice inicial (1-" (itoa (length pts)) ") <1>: "))) (1))
        hor (/= (strcase (getstring "\nSentido [Horario/Antihorario] <Horario>: ")) "A")
        h   (cond ((getreal "\nAltura de texto <2.0>: ")) (2.0))
        p0  (getpoint "\nEsquina superior izquierda de la planilla: "))
  (urb:cuadro-coord pts ini hor h p0)
  (princ))

(defun urb:cuadro-coord (pts ini hor h p0 / n fh y i a b anchos x cols fila k area)
  ;; planilla LADO/RUMBO/DIST/VERTICE/ESTE/NORTE; numera P1..Pn desde ini, horario si hor
  (setq n (length pts))
  ;; reordenar: empezar en ini y en el sentido pedido
  (setq area 0.0 i 0)
  (repeat n
    (setq a (nth i pts) b (nth (rem (1+ i) n) pts)
          area (+ area (- (* (car a) (cadr b)) (* (car b) (cadr a)))) i (1+ i)))
  (if (or (and hor (> area 0)) (and (not hor) (< area 0))) (setq pts (reverse pts)))
  (setq ini (rem (1- ini) n))
  (setq pts (append (member (nth ini pts) pts) (reverse (cdr (member (nth ini pts) (reverse pts))))))
  (urb:capa "VERTICES" 7) (urb:capa "CUADROS" 7)
  (setq k 1)
  (foreach p pts
    (urb:txt (strcat "P" (itoa k)) (polar p (/ pi 4) (* h 1.5)) (* h 1.2) 0.0 "VERTICES")
    (setq k (1+ k)))
  (setq fh (* h 1.9) y (cadr p0)
        anchos (list 9 17 9 8 15 16))
  (urb:txt "PLANILLA DE COORDENADAS UTM WGS84 Z19" (list (+ (car p0) (* h 37)) (+ y (* fh 0.7))) (* h 1.3) 0.0 "CUADROS")
  (setq cols (list (list "LADO" "RUMBO" "DIST. m" "VERTICE" "ESTE" "NORTE")) i 0)
  (repeat n
    (setq a (nth i pts) b (nth (rem (1+ i) n) pts))
    (setq cols (append cols (list (list (strcat "P" (itoa (1+ i)) "-P" (itoa (1+ (rem (1+ i) n))))
                                        (urb:rumbo a b) (urb:f2 (distance a b))
                                        (strcat "P" (itoa (1+ i))) (urb:f2 (car a)) (urb:f2 (cadr a))))))
    (setq i (1+ i)))
  (foreach fila cols
    (urb:linea (list (car p0) y) (list (+ (car p0) (* h 74)) y) "CUADROS")
    (setq x (car p0) k 0)
    (foreach v fila
      (urb:txt v (list (+ x (* h (nth k anchos) 0.5)) (- y (/ fh 2))) h 0.0 "CUADROS")
      (setq x (+ x (* h (nth k anchos))) k (1+ k)))
    (setq y (- y fh)))
  (urb:linea (list (car p0) y) (list (+ (car p0) (* h 74)) y) "CUADROS")
  (setq x (car p0))
  (urb:linea (list x (cadr p0)) (list x y) "CUADROS")
  (foreach w anchos
    (setq x (+ x (* h w)))
    (urb:linea (list x (cadr p0)) (list x y) "CUADROS"))
  (urb:txt (strcat "SUPERFICIE = " (urb:f2 (abs (/ area 2.0))) " m2")
           (list (+ (car p0) (* h 37)) (- y (* fh 0.8))) (* h 1.1) 0.0 "CUADROS")
  (abs (/ area 2.0)))

(princ "\nurb_tools cargado: MODLOTE, NUMLOTES, CUADROMZ, CUADROCOORD.")
(princ)
