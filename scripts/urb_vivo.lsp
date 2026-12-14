;;; urb_vivo.lsp - Ediciones EN VIVO de una urbanizacion en AutoCAD (via MCP autocad / ejecutar_lisp)
;;; Probado en AutoCAD 2021 con "PLANO GENERAL URBANIZACION VIA TREN.dwg" (2026-12-14).
;;; Capas esperadas (las de lotizar.py): MANZANAS, LOTES, RADIO, AREA_VERDE, EQUIPAMIENTO,
;;; TXT_LOTE ("LOTE Nº n"), TXT_SUP ("300.00 m²"), COTAS_LOTES, TXT_MANZANA ("Mz-A"), TXT_VIAS, EJES_VIA.
;;; Cargar:  (load "C:/Users/<tu_usuario>/.claude/skills/urbanizaciones/scripts/urb_vivo.lsp")
;;; OJO: AutoLISP no distingue mayusculas. Nunca uses variables globales llamadas T, R/r, L16/l16,
;;; TOT/tot, RES/res a la vez: se pisan. Todas las funciones de aqui usan prefijo urbv: y locales.

(vl-load-com)

;;; ---------- geometria basica ----------
(defun urbv:pts (en / vs r)            ; vertices 2D de una LWPOLYLINE
  (setq vs (vlax-get (vlax-ename->vla-object en) 'Coordinates))
  (while vs (setq r (cons (list (car vs) (cadr vs)) r) vs (cddr vs))) (reverse r))
(defun urbv:setpts (en pl) (vlax-put (vlax-ename->vla-object en) 'Coordinates (apply 'append pl)))
(defun urbv:dedup (l) (if (equal (car l) (last l) 0.001) (reverse (cdr (reverse l))) l))
(defun urbv:area (pl / s n i a b) (setq s 0 n (length pl) i 0)
  (repeat n (setq a (nth i pl) b (nth (rem (1+ i) n) pl) s (+ s (- (* (car a) (cadr b)) (* (car b) (cadr a)))) i (1+ i)))
  (abs (/ s 2.0)))
(defun urbv:cent (pl) (list (/ (apply '+ (mapcar 'car pl)) (length pl)) (/ (apply '+ (mapcar 'cadr pl)) (length pl))))
(defun urbv:mid (a b) (mapcar '(lambda (x y) (/ (+ x y) 2.0)) a b))
(defun urbv:inpoly (p pl / c n i a b) (setq c nil n (length pl) i 0)
  (repeat n (setq a (nth i pl) b (nth (rem (1+ i) n) pl))
    (if (and (/= (> (cadr a) (cadr p)) (> (cadr b) (cadr p)))
             (< (car p) (+ (car a) (/ (* (- (car b) (car a)) (- (cadr p) (cadr a))) (- (cadr b) (cadr a))))))
      (setq c (not c)))
    (setq i (1+ i))) c)
(defun urbv:simp (pl / r) (foreach p pl (if (or (null r) (> (distance p (car r)) 0.6)) (setq r (cons p r)))) (reverse r))
(defun urbv:dropcol (pl / n i r a b c) (setq n (length pl) i 0)  ; quita vertices colineales
  (repeat n (setq a (nth (rem (+ i n -1) n) pl) b (nth i pl) c (nth (rem (1+ i) n) pl))
    (if (> (abs (sin (- (angle a b) (angle b c)))) 0.002) (setq r (cons b r))) (setq i (1+ i))) (reverse r))
(defun urbv:cross (o a b) (- (* (- (car a) (car o)) (- (cadr b) (cadr o))) (* (- (cadr a) (cadr o)) (- (car b) (car o)))))
(defun urbv:hull (pts / s lo up)       ; envolvente convexa (une lote + AV sin el arco del ochave)
  (setq s (vl-sort pts '(lambda (a b) (if (equal (car a) (car b) 1e-9) (< (cadr a) (cadr b)) (< (car a) (car b))))))
  (foreach p s (while (and (cdr lo) (<= (urbv:cross (cadr lo) (car lo) p) 1e-6)) (setq lo (cdr lo))) (setq lo (cons p lo)))
  (foreach p (reverse s) (while (and (cdr up) (<= (urbv:cross (cadr up) (car up) p) 1e-6)) (setq up (cdr up))) (setq up (cons p up)))
  (urbv:dropcol (append (reverse (cdr lo)) (reverse (cdr up)))))
(defun urbv:side (p o d) (- (* (cos d) (- (cadr p) (cadr o))) (* (sin d) (- (car p) (car o)))))
(defun urbv:clip (pl o d / out n i a b sa sb)  ; conserva el semiplano a la izquierda de la recta (o, angulo d)
  (setq n (length pl) i 0)
  (repeat n (setq a (nth i pl) b (nth (rem (1+ i) n) pl) sa (urbv:side a o d) sb (urbv:side b o d))
    (if (>= sa 0) (setq out (append out (list a))))
    (if (< (* sa sb) 0) (setq out (append out (list (inters a b o (polar o d 1.0) nil)))))
    (setq i (1+ i))) out)

;;; Parte el poligono U en N lotes de IGUAL area con cortes paralelos al angulo d
;;; (d = direccion del fondo de los lotes, p.ej. (angle esquina_calle esquina_fondo)).
;;; ref = punto del lado donde empieza la numeracion. Devuelve la lista de poligonos desde ref.
(defun urbv:partir (U d n ref / tot sref nn res resto k lo hi m o pr dl dh)
  (setq tot (urbv:area U) nn (+ d (/ pi 2)) resto U k 1)
  (repeat (1- n)
    (setq pr (mapcar '(lambda (p) (urbv:side p ref d)) resto) lo (apply 'min pr) hi (apply 'max pr)
          sref (if (> (- hi 0) (- 0 lo)) 1 -1)
          dl (if (> sref 0) (+ d pi) d) dh (if (> sref 0) d (+ d pi)))
    (repeat 80 (setq m (/ (+ lo hi) 2) o (polar ref nn m))
      (if (< (urbv:area (urbv:clip resto o dl)) (/ tot n)) (if (> sref 0) (setq lo m) (setq hi m)) (if (> sref 0) (setq hi m) (setq lo m))))
    (setq res (append res (list (urbv:clip resto o dl))) resto (urbv:clip resto o dh) ref o k (1+ k)))
  (append res (list resto)))

;;; ---------- crear y leer entidades ----------
(defun urbv:mkpl (pts lay)  ; SIEMPRE en el Modelo (si la pestaña activa es un Layout, entmake la mandaria alli)
  (entmakex (append (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") '(67 . 0) '(410 . "Model") (cons 8 lay)
                          '(100 . "AcDbPolyline") (cons 90 (length pts)) '(70 . 1))
                    (mapcar '(lambda (p) (cons 10 p)) pts))))
(defun urbv:txtin (pl lays / ss i r e)  ; textos del Modelo dentro de pl en esas capas
  (if (setq ss (ssget "_X" '((0 . "TEXT") (410 . "Model"))))
    (progn (setq i 0) (repeat (sslength ss) (setq e (entget (ssname ss i)))
      (if (and (member (cdr (assoc 8 e)) lays) (urbv:inpoly (cdr (assoc 10 e)) pl)) (setq r (cons (ssname ss i) r))) (setq i (1+ i))))) r)
(defun urbv:settxt (en s) (entmod (subst (cons 1 s) (assoc 1 (entget en)) (entget en))))
(defun urbv:cptxt (tpl s pt ang / e n)   ; copia un texto plantilla (ename) con otro valor, punto y giro
  (setq e (vl-remove-if '(lambda (x) (member (car x) '(-1 5 330))) (entget tpl)))
  (setq e (subst (cons 1 s) (assoc 1 e) e) e (subst (cons 10 pt) (assoc 10 e) e) e (subst (cons 11 pt) (assoc 11 e) e) e (subst (cons 50 ang) (assoc 50 e) e))
  (entmakex e))
(defun urbv:legible (a) (if (and (> a (* 0.5 pi)) (<= a (* 1.5 pi))) (- a pi) a))
(defun urbv:cota (tpl a b cen) (urbv:cptxt tpl (rtos (distance a b) 2 2) (polar (urbv:mid a b) (angle (urbv:mid a b) cen) 1.0) (urbv:legible (angle a b))))
(defun urbv:alfrente (h / e n)  ; re-crea el texto para que quede encima del sombreado
  (setq e (vl-remove-if '(lambda (x) (member (car x) '(-1 5 330))) (entget h)) n (entmakex e)) (entdel h) n)
(defun urbv:mz (letra / ss pg h)  ; polilinea MANZANAS que contiene el texto "Mz-<letra>"
  (setq ss (ssget "_X" (list '(0 . "TEXT") (cons 1 (strcat "Mz-" letra)))) pg (cdr (assoc 10 (entget (ssname ss 0)))))
  (vlax-for o (vla-get-ModelSpace (vla-get-ActiveDocument (vlax-get-acad-object)))
    (if (and (= (vla-get-ObjectName o) "AcDbPolyline") (= (vla-get-Layer o) "MANZANAS") (urbv:inpoly pg (urbv:pts (vlax-vla-object->ename o)))) (setq h (vlax-vla-object->ename o)))) h)
(defun urbv:lote (mz n / mp ss i e r)  ; polilinea LOTES del "LOTE Nº n" dentro de la manzana mz (ename)
  (setq mp (urbv:pts mz) ss (ssget "_X" (list '(0 . "TEXT") (cons 1 (strcat "LOTE Nº " (itoa n))))) i 0)
  (repeat (sslength ss) (setq e (entget (ssname ss i)))
    (if (urbv:inpoly (cdr (assoc 10 e)) mp)
      (vlax-for o (vla-get-ModelSpace (vla-get-ActiveDocument (vlax-get-acad-object)))
        (if (and (= (vla-get-ObjectName o) "AcDbPolyline") (= (vla-get-Layer o) "LOTES") (urbv:inpoly (cdr (assoc 10 e)) (urbv:pts (vlax-vla-object->ename o)))) (setq r (vlax-vla-object->ename o)))))
    (setq i (1+ i))) r)
(defun urbv:sombrear (en lay / hh)  ; SOLID asociado a una polilinea (rehacer tras editar AV/equipamiento)
  (setq hh (vla-AddHatch (vla-get-ModelSpace (vla-get-ActiveDocument (vlax-get-acad-object))) acHatchPatternTypePreDefined "SOLID" :vlax-true))
  (vla-AppendOuterLoop hh (vlax-make-variant (vlax-safearray-fill (vlax-make-safearray vlax-vbObject '(0 . 0)) (list (vlax-ename->vla-object en)))))
  (vla-put-Layer hh lay) (vla-Evaluate hh) hh)

;;; ---------- union de manzana (sin PEDIT: PEDIT por MCP se queda esperando y cancela el LISP) ----------
(defun urbv:chain (segs / pts cur f)
  (setq cur (cadr (car segs)) pts (list (car (car segs))) segs (cdr segs))
  (while segs (setq f nil)
    (foreach s segs (if (and (null f) (or (equal (car s) cur 0.01) (equal (cadr s) cur 0.01))) (setq f s)))
    (if f (setq pts (cons cur pts) cur (if (equal (car f) cur 0.01) (cadr f) (car f)) segs (vl-remove f segs)) (setq segs nil)))
  (urbv:dropcol (reverse pts)))
(defun urbv:unir-mz (mz U / ms tmp r1 r2 ex segs)  ; mz (ename MANZANAS) := mz U poligono U
  (setq ms (vla-get-ModelSpace (vla-get-ActiveDocument (vlax-get-acad-object))) tmp (urbv:mkpl U "MANZANAS"))
  (setq r1 (car (vlax-invoke ms 'AddRegion (list (vlax-ename->vla-object mz)))) r2 (car (vlax-invoke ms 'AddRegion (list (vlax-ename->vla-object tmp)))))
  (vla-Boolean r1 acUnion r2) (entdel tmp)
  (setq ex (vlax-invoke r1 'Explode)) (vla-Delete r1)
  (setq segs (mapcar '(lambda (o) (list (reverse (cdr (reverse (vlax-get o 'StartPoint)))) (reverse (cdr (reverse (vlax-get o 'EndPoint)))))) ex))
  (foreach o ex (vla-Delete o))
  (urbv:setpts mz (urbv:chain segs)))

;;; ---------- renumerar ----------
(defun urbv:renumerar (mz desde delta / mp ss i e k)  ; suma delta a los "LOTE Nº k" con k >= desde dentro de mz
  (setq mp (urbv:pts mz) ss (ssget "_X" '((0 . "TEXT") (8 . "TXT_LOTE") (410 . "Model"))) i 0)
  (repeat (sslength ss) (setq e (entget (ssname ss i)))
    (if (urbv:inpoly (cdr (assoc 10 e)) mp)
      (progn (setq k (atoi (substr (cdr (assoc 1 e)) 9)))
        (if (>= k desde) (entmod (subst (cons 1 (strcat "LOTE Nº " (itoa (+ k delta)))) (assoc 1 e) e)))))
    (setq i (1+ i))))

;;; Dibuja lotes nuevos con rotulo, superficie y cotas de todos sus lados.
;;; tLote/tSup/tCota = enames de textos plantilla existentes (un "LOTE Nº", un "300.00 m²", una cota).
(defun urbv:dibujar-lotes (polis num0 tLote tSup tCota / ang k c i pl n)
  (setq ang (cdr (assoc 50 (entget tLote))) n num0)
  (foreach pl polis
    (setq k (length pl) c (urbv:cent pl)) (urbv:mkpl pl "LOTES")
    (urbv:cptxt tLote (strcat "LOTE Nº " (itoa n)) (polar c (+ ang (/ pi 2)) 0.4) ang)
    (urbv:cptxt tSup (strcat (rtos (urbv:area pl) 2 2) " m²") (polar c (- ang (/ pi 2)) 1.4) ang)
    (setq i 0) (repeat k (urbv:cota tCota (nth i pl) (nth (rem (1+ i) k) pl) c) (setq i (1+ i)))
    (setq n (1+ n))))

;;; ---------- ochave R en una esquina viva (lote y manzana comparten el vertice V) ----------
(defun urbv:fillet (en V Rr / o l n i A B th tt P1 P2 cr bul)
  (setq o (vlax-ename->vla-object en) l (urbv:dedup (urbv:pts en)) n (length l) i 0)
  (while (and (< i n) (not (equal (nth i l) V 0.01))) (setq i (1+ i)))
  (if (< i n) (progn
    (setq A (nth (rem (+ i n -1) n) l) B (nth (rem (1+ i) n) l))
    (setq th (abs (- (angle V A) (angle V B)))) (if (> th pi) (setq th (- (* 2 pi) th)))
    (setq tt (/ Rr (/ (sin (/ th 2)) (cos (/ th 2)))) P1 (polar V (angle V A) tt) P2 (polar V (angle V B) tt))
    (setq cr (urbv:cross A V B) bul (* (if (> cr 0) 1 -1) (/ (sin (/ (- pi th) 4)) (cos (/ (- pi th) 4)))))
    (vlax-put o 'Coordinates (apply 'append (append (urbv:sub l 0 i) (list P1 P2) (urbv:sub l (1+ i) nil))))
    (vla-put-Closed o :vlax-true) (vla-SetBulge o i bul) (list P1 P2 bul))))
(defun urbv:sub (l s c / r i) (setq i 0) (foreach x l (if (and (>= i s) (or (null c) (< i (+ s c)))) (setq r (cons x r))) (setq i (1+ i))) (reverse r))
(defun urbv:ochave (lote mz V tRadio / r)  ; tRadio = ename de un texto "R=5m" existente
  (setq r (urbv:fillet lote V 5.0)) (urbv:fillet mz V 5.0)
  (entmakex (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") '(67 . 0) '(410 . "Model") '(8 . "RADIO") '(100 . "AcDbPolyline")
                  '(90 . 2) '(70 . 0) (cons 10 (car r)) (cons 42 (caddr r)) (cons 10 (cadr r)) '(42 . 0.0)))
  (urbv:cptxt tRadio "R=5m" (polar V (angle V (urbv:mid (car r) (cadr r))) -0.5) (cdr (assoc 50 (entget tRadio))))
  (vla-get-Area (vlax-ename->vla-object lote)))

;;; ---------- imagen satelital: ocultarla para que captura_dibujo muestre los vectores ----------
(defun urbv:imagenes (vis) (vlax-for o (vla-get-ModelSpace (vla-get-ActiveDocument (vlax-get-acad-object)))
  (if (= (vla-get-ObjectName o) "AcDbRasterImage") (vla-put-Visible o (if vis :vlax-true :vlax-false)))))

(princ "\nurb_vivo cargado: urbv:partir urbv:unir-mz urbv:renumerar urbv:dibujar-lotes urbv:ochave urbv:imagenes")
(princ)
