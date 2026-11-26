-- =====================================================================
--  FeedBack SENA - Base de datos PostgreSQL (esquema + datos de ejemplo)
--  Origen: BDFB8.sql (pg_dump 18.6), limpiado para que se pueda ejecutar
--  en PostgreSQL 12+ con psql, pgAdmin o HeidiSQL.
--
--  Uso (crea primero la base vacia "FeedBack"):
--      createdb -U postgres FeedBack
--      psql -U postgres -d FeedBack -f feedback_postgres.sql
--
--  En HeidiSQL: Nueva sesion -> Tipo de red: PostgreSQL (TCP/IP),
--  abrir la base FeedBack y cargar este archivo (Archivo > Cargar archivo SQL).
-- =====================================================================
--
-- PostgreSQL database dump
--

-- Dumped from database version 18.6
-- Dumped by pg_dump version 18.6

-- Started on 2026-11-12 09:24:36

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 870 (class 1247 OID 29956)
-- Name: tipoestadoaprendiz; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.tipoestadoaprendiz AS ENUM (
    'En formación',
    'Deserción'
);

--
-- TOC entry 873 (class 1247 OID 29962)
-- Name: tipoident; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.tipoident AS ENUM (
    'CC',
    'TI',
    'CE',
    'PPT'
);

--
-- TOC entry 876 (class 1247 OID 29972)
-- Name: tipomodalidad; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.tipomodalidad AS ENUM (
    'Presencial',
    'Virtual',
    'Mixta'
);

--
-- TOC entry 879 (class 1247 OID 29980)
-- Name: tiponivelformacion; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.tiponivelformacion AS ENUM (
    'Operario',
    'Auxiliar',
    'Técnico',
    'Tecnólogo',
    'Especialización Técnica',
    'Especialización Tecnológica'
);

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 219 (class 1259 OID 29993)
-- Name: administracion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.administracion (
    idadmin integer NOT NULL,
    nombres character varying(50) NOT NULL,
    apellidos character varying(50) NOT NULL,
    numdoc character varying(20) NOT NULL,
    correo character varying(100) NOT NULL,
    "contraseña" character varying(255) NOT NULL,
    nombreusuario character varying(50) NOT NULL
);

--
-- TOC entry 220 (class 1259 OID 30005)
-- Name: administracion_idadmin_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.administracion_idadmin_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5156 (class 0 OID 0)
-- Dependencies: 220
-- Name: administracion_idadmin_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.administracion_idadmin_seq OWNED BY public.administracion.idadmin;

--
-- TOC entry 221 (class 1259 OID 30006)
-- Name: aprendiz; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.aprendiz (
    idaprendiz integer NOT NULL,
    nombres character varying(50) NOT NULL,
    apellidos character varying(50) NOT NULL,
    correo character varying(100),
    contrasena character varying(255),
    tipodoc public.tipoident DEFAULT 'TI'::public.tipoident NOT NULL,
    numdoc character varying(20) NOT NULL,
    idadmin integer NOT NULL,
    estado public.tipoestadoaprendiz DEFAULT 'En formación'::public.tipoestadoaprendiz NOT NULL,
    token_recuperacion character varying(500),
    token_expiracion timestamp without time zone,
    numeroficha character varying(20),
    programa character varying(100),
    celular character varying(20)
);

--
-- TOC entry 222 (class 1259 OID 30022)
-- Name: aprendiz_idaprendiz_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.aprendiz_idaprendiz_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5157 (class 0 OID 0)
-- Dependencies: 222
-- Name: aprendiz_idaprendiz_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.aprendiz_idaprendiz_seq OWNED BY public.aprendiz.idaprendiz;

--
-- TOC entry 223 (class 1259 OID 30023)
-- Name: asignacion_instructor; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.asignacion_instructor (
    idasignacion integer NOT NULL,
    idinstructor integer NOT NULL,
    idtrimestre integer NOT NULL,
    habilitado boolean DEFAULT true NOT NULL,
    numeroficha character varying(20) NOT NULL
);

--
-- TOC entry 224 (class 1259 OID 30033)
-- Name: asignacion_instructor_idasignacion_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.asignacion_instructor_idasignacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5158 (class 0 OID 0)
-- Dependencies: 224
-- Name: asignacion_instructor_idasignacion_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.asignacion_instructor_idasignacion_seq OWNED BY public.asignacion_instructor.idasignacion;

--
-- TOC entry 225 (class 1259 OID 30046)
-- Name: criterio; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.criterio (
    idcriterio integer NOT NULL,
    textocriterio text NOT NULL
);

--
-- TOC entry 226 (class 1259 OID 30053)
-- Name: criterio_idcriterio_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.criterio_idcriterio_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5159 (class 0 OID 0)
-- Dependencies: 226
-- Name: criterio_idcriterio_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.criterio_idcriterio_seq OWNED BY public.criterio.idcriterio;

--
-- TOC entry 227 (class 1259 OID 30054)
-- Name: detalle_evaluacion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.detalle_evaluacion (
    iddetalle integer NOT NULL,
    idevaluacion integer NOT NULL,
    idcriterio integer NOT NULL,
    calificacion integer NOT NULL,
    CONSTRAINT detalle_evaluacion_calificacion_check CHECK (((calificacion >= 1) AND (calificacion <= 5)))
);

--
-- TOC entry 228 (class 1259 OID 30062)
-- Name: detalle_evaluacion_iddetalle_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.detalle_evaluacion_iddetalle_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5160 (class 0 OID 0)
-- Dependencies: 228
-- Name: detalle_evaluacion_iddetalle_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.detalle_evaluacion_iddetalle_seq OWNED BY public.detalle_evaluacion.iddetalle;

--
-- TOC entry 229 (class 1259 OID 30063)
-- Name: evaluacion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.evaluacion (
    idevaluacion integer NOT NULL,
    fecha timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    inicio date NOT NULL,
    fin date NOT NULL,
    comentario character varying(500),
    evaluado boolean DEFAULT false NOT NULL,
    idaprendiz integer NOT NULL,
    idinstructor integer NOT NULL,
    idtrimestre integer NOT NULL
);

--
-- TOC entry 230 (class 1259 OID 30078)
-- Name: evaluacion_idevaluacion_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.evaluacion_idevaluacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5161 (class 0 OID 0)
-- Dependencies: 230
-- Name: evaluacion_idevaluacion_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.evaluacion_idevaluacion_seq OWNED BY public.evaluacion.idevaluacion;

--
-- TOC entry 231 (class 1259 OID 30092)
-- Name: formulario_criterio; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.formulario_criterio (
    idformulario integer NOT NULL,
    idcriterio integer NOT NULL
);

--
-- TOC entry 232 (class 1259 OID 30097)
-- Name: formulario_evaluacion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.formulario_evaluacion (
    idformulario integer NOT NULL,
    fecha_inicio date NOT NULL,
    fecha_fin date NOT NULL,
    estado boolean DEFAULT true NOT NULL,
    idadmin integer NOT NULL,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    idtrimestre integer
);

--
-- TOC entry 233 (class 1259 OID 30108)
-- Name: formulario_evaluacion_idformulario_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.formulario_evaluacion_idformulario_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5162 (class 0 OID 0)
-- Dependencies: 233
-- Name: formulario_evaluacion_idformulario_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.formulario_evaluacion_idformulario_seq OWNED BY public.formulario_evaluacion.idformulario;

--
-- TOC entry 234 (class 1259 OID 30109)
-- Name: instructor; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.instructor (
    idinstructor integer NOT NULL,
    nombres character varying(50) NOT NULL,
    apellidos character varying(50) NOT NULL,
    contrasena character varying(255) NOT NULL,
    foto_url character varying(2048),
    numdoc character varying(20) NOT NULL,
    idadmin integer NOT NULL,
    token_recuperacion character varying(500),
    token_expiracion timestamp without time zone,
    planta_contrato character varying(50),
    correo_personal character varying(100),
    correo_sena character varying(100)
);

--
-- TOC entry 235 (class 1259 OID 30124)
-- Name: instructor_idinstructor_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.instructor_idinstructor_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5163 (class 0 OID 0)
-- Dependencies: 235
-- Name: instructor_idinstructor_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.instructor_idinstructor_seq OWNED BY public.instructor.idinstructor;

--
-- TOC entry 236 (class 1259 OID 30132)
-- Name: trimestre; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.trimestre (
    idtrimestre integer NOT NULL,
    nombretrimestre character varying(20) NOT NULL,
    fechainicio date NOT NULL,
    fechafin date NOT NULL,
    estado boolean DEFAULT true NOT NULL
);

--
-- TOC entry 237 (class 1259 OID 30141)
-- Name: trimestre_idtrimestre_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.trimestre_idtrimestre_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- TOC entry 5164 (class 0 OID 0)
-- Dependencies: 237
-- Name: trimestre_idtrimestre_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.trimestre_idtrimestre_seq OWNED BY public.trimestre.idtrimestre;

--
-- TOC entry 4912 (class 2604 OID 30142)
-- Name: administracion idadmin; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.administracion ALTER COLUMN idadmin SET DEFAULT nextval('public.administracion_idadmin_seq'::regclass);

--
-- TOC entry 4913 (class 2604 OID 30143)
-- Name: aprendiz idaprendiz; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aprendiz ALTER COLUMN idaprendiz SET DEFAULT nextval('public.aprendiz_idaprendiz_seq'::regclass);

--
-- TOC entry 4916 (class 2604 OID 30144)
-- Name: asignacion_instructor idasignacion; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.asignacion_instructor ALTER COLUMN idasignacion SET DEFAULT nextval('public.asignacion_instructor_idasignacion_seq'::regclass);

--
-- TOC entry 4918 (class 2604 OID 30146)
-- Name: criterio idcriterio; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.criterio ALTER COLUMN idcriterio SET DEFAULT nextval('public.criterio_idcriterio_seq'::regclass);

--
-- TOC entry 4919 (class 2604 OID 30147)
-- Name: detalle_evaluacion iddetalle; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detalle_evaluacion ALTER COLUMN iddetalle SET DEFAULT nextval('public.detalle_evaluacion_iddetalle_seq'::regclass);

--
-- TOC entry 4920 (class 2604 OID 30148)
-- Name: evaluacion idevaluacion; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion ALTER COLUMN idevaluacion SET DEFAULT nextval('public.evaluacion_idevaluacion_seq'::regclass);

--
-- TOC entry 4923 (class 2604 OID 30150)
-- Name: formulario_evaluacion idformulario; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_evaluacion ALTER COLUMN idformulario SET DEFAULT nextval('public.formulario_evaluacion_idformulario_seq'::regclass);

--
-- TOC entry 4926 (class 2604 OID 30151)
-- Name: instructor idinstructor; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.instructor ALTER COLUMN idinstructor SET DEFAULT nextval('public.instructor_idinstructor_seq'::regclass);

--
-- TOC entry 4927 (class 2604 OID 30153)
-- Name: trimestre idtrimestre; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trimestre ALTER COLUMN idtrimestre SET DEFAULT nextval('public.trimestre_idtrimestre_seq'::regclass);

--
-- TOC entry 5132 (class 0 OID 29993)
-- Dependencies: 219
-- Data for Name: administracion; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.administracion (idadmin, nombres, apellidos, numdoc, correo, "contraseña", nombreusuario) VALUES ('1', 'ADMIN', 'CGMLTI', '1020304050', 'a@a.a', 'admin1020304050', '1020304050');

--
-- TOC entry 5134 (class 0 OID 30006)
-- Dependencies: 221
-- Data for Name: aprendiz; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('1', 'Kevin Santiago', 'Casallas Montaña', 'kevincasallas266@gmail.com', 'aprendiz1024507392', 'CC', '1024507392', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('2', 'Maira Daniela', 'Ramirez Anzola', 'danielamaira69@gmail.com', 'aprendiz1013618211', 'TI', '1013618211', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('3', 'Breiner Stanly', 'Muñóz Martinez', 'breiner1munoz@gmail.com', '1013619416', 'TI', '1013619416', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('4', 'Maria Valentina', 'Costilla Martínez', 'martinezvalentina2943@gmail.com', 'aprendiz1034292710', 'TI', '1034292710', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('5', 'Naomy Michell', 'Briceño Mendez', 'salome09mendez@gmail.com', 'aprendiz1141716868', 'TI', '1141716868', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('6', 'Jorge Emanuel', 'Sabogal Bolaños', 'jsabogal167@gmail.com', 'aprendiz1029960238', 'TI', '1029960238', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('8', 'Laura Catalina', 'Obando Puentes', 'Laura1catalina1@gmail.com', 'aprendiz1021677145', 'CC', '1021677145', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('9', 'Andrés Felipe', 'Ospina Aponte', 'liss.liss2803@gmail.com', 'aprendiz1023892265', 'CC', '1023892265', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('10', 'Laura Sofía', 'Villareal Chacón', 'lauravillarealchacon@gmail.com', 'aprendiz1023913629', 'TI', '1023913629', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('11', 'Johan stiven', 'Prato cuesta', 'johanspc07@gmail.com', 'aprendiz1014481317', 'CC', '1014481317', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('12', 'Oscar Andrés', 'Navarro Ochoa', 'Navarroochoaoscarandres13@gmail.com', 'aprendiz1019029002', 'CC', '1019029002', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('13', 'Jiselt', 'Zambrano', 'jiseltzambrano@gmail.com', 'aprendiz1023901967', 'CC', '1023901967', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('14', 'David Samuel', 'Perez Culma', 'david0720perez@gmail.com', 'aprendiz1021315154', 'TI', '1021315154', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('15', 'Lincoln Eduardo', 'Castro Esquivel', 'castroesquivellincolneduardo@gmail.com', 'aprendiz1077726089', 'CC', '1077726089', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('16', 'Luís Camilo', 'Rojas Rueda', 'luiscamilorojasrueda@gmail.com', 'aprendiz1033104574', 'TI', '1033104574', '1', 'En formación', NULL, NULL, '1', 'MARTES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('17', 'Andrés Camilo', 'Ruiz Gómez', 'andreselpollo246@gmail.com', 'aprendiz1023382754', 'TI', '1023382754', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('18', 'Laura', 'Espinosa', 'Lauraaespinosa0@gmail.com', 'aprendiz1023275687', 'CC', '1023275687', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('19', 'Sergio', 'Gonzalez', 'sergioenriquegonzalezsalinas@gmail.com', 'aprendiz1141116810', 'CC', '1141116810', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('20', 'Mariana', 'Castellanos Parra', 'marianacastellanosparra676@gmail.com', 'aprendiz1013269683', 'TI', '1013269683', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('21', 'Kevin sebastian', 'Penagos hernandez', 'kevinpenagos0320@gmail.com', 'aprendiz1034663426', 'CC', '1034663426', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('22', 'Hamilton', 'Soriano Casas', 'hamiltonsoriano17@gmail.com', 'aprendiz1141716143', 'CC', '1141716143', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('23', 'Cesar Daniel', 'Uzcategui Rojas', 'cesaruzcateguinacun@gmail.com', 'aprendiz5349955', 'PPT', '5349955', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('24', 'Juan Sebastian', 'Ascencio Soba', 'sebastianjs0822@gmail.com', 'aprendiz1016954083', 'CC', '1016954083', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('25', 'María Alejandra', 'González', 'mariagonzaleza029@gmail.com', 'aprendiz1028487238', 'CC', '1028487238', '1', 'En formación', NULL, NULL, '2', 'MIÉRCOLES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('26', 'Ashley', 'Herrera', 'celisashley65@gmail.com', 'aprendiz1013117435', 'CC', '1013117435', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('27', 'Jhon Alejandro', 'Sáenz cubi', 'alejandrosaenz091077@gmail.com', 'aprendiz1077860145', 'TI', '1077860145', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('28', 'Freimary José', 'Reyes Gonzalez', 'freimary2604@gmail.com', 'aprendiz4950537', 'PPT', '4950537', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('29', 'Cristian', 'Alfonso', 'alfonsocristian225@gmail.com', 'aprendiz1013114135', 'CC', '1013114135', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('30', 'Jhon Alexander', 'Tarazona Mahecha', 'tjhon837@gmail.com', 'aprendiz1022948918', 'CC', '1022948918', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('31', 'Juana Valentina', 'Ramirez Gonzalez', 'valerz1206@gmail.com', 'aprendiz1024511991', 'TI', '1024511991', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('32', 'Valentina', 'Paez', 'vpaez5263@gmail.com', 'aprendiz1016027292', 'CC', '1016027292', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('33', 'Samuel', 'Castro Vanegas', 'samuel.castro.van27@gmail.com', 'aprendiz1034289553', 'CC', '1034289553', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('34', 'Carlos Julian', 'Sanchez Tovar', 'carlosjulian1125@gmail.com', 'aprendiz1018439643', 'TI', '1018439643', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('35', 'Juan David', 'Tovar Silva', 'juantovar2008z@gmail.com', 'aprendiz1028943377', 'CC', '1028943377', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('36', 'Ivon Briyith', 'Rodríguez Novoa', 'ivonr0640@gmail.com', 'aprendiz1014215215', 'CC', '1014215215', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('37', 'Sebastián', 'Vqsquez', 'Matiawsena2008@gmqil.com', 'aprendiz1141322201', 'TI', '1141322201', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('38', 'Cristian David', 'Moreno González', 'cristiandamogo913@gmail.com', 'aprendiz1022963050', 'CC', '1022963050', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);
INSERT INTO public.aprendiz (idaprendiz, nombres, apellidos, correo, contrasena, tipodoc, numdoc, idadmin, estado, token_recuperacion, token_expiracion, numeroficha, programa, celular) VALUES ('39', 'Reggie Fabián', 'Rojas Rincon', 'reggie.faro@gmail.com', 'aprendiz1014669780', 'CC', '1014669780', '1', 'En formación', NULL, NULL, '3', 'JUEVES FERIA ADSO', NULL);

--
-- TOC entry 5136 (class 0 OID 30023)
-- Dependencies: 223
-- Data for Name: asignacion_instructor; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('1', '8', '1', 't', '1');
INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('2', '10', '1', 't', '1');
INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('3', '9', '2', 't', '2');
INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('4', '10', '2', 't', '2');
INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('5', '9', '3', 't', '3');
INSERT INTO public.asignacion_instructor (idasignacion, idinstructor, idtrimestre, habilitado, numeroficha) VALUES ('6', '8', '3', 't', '3');

--
-- TOC entry 5138 (class 0 OID 30046)
-- Dependencies: 225
-- Data for Name: criterio; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('1', 'El expositor explica de forma clara y directa la necesidad o el problema que el software busca resolver antes de mostrar la interfaz.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('2', 'El expositor distribuye adecuadamente el tiempo entre la introducción teórica, la demostración y la participación de los voluntarios.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('3', 'El expositor invita a los voluntarios de forma motivadora y explica con precisión qué rol van a desempeñar o qué tarea específica deben realizar.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('4', 'El expositor da instrucciones breves y directas al voluntario para guiar su interacción sin sesgar su experiencia de uso.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('5', 'Mantiene una postura abierta, contacto visual directo con el público (y no solo fijado en la pantalla) y maneja el espacio de la exposición con seguridad.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('6', 'El expositor explica de forma clara y directa la necesidad o el problema que el software busca resolver antes de mostrar la interfaz.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('7', 'El expositor distribuye adecuadamente el tiempo entre la introducción teórica, la demostración y la participación de los voluntarios.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('8', 'El expositor invita a los voluntarios de forma motivadora y explica con precisión qué rol van a desempeñar o qué tarea específica deben realizar.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('9', 'El expositor da instrucciones breves y directas al voluntario para guiar su interacción sin sesgar su experiencia de uso.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('10', 'Mantiene una postura abierta, contacto visual directo con el público (y no solo fijado en la pantalla) y maneja el espacio de la exposición con seguridad.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('11', 'El expositor explica de forma clara y directa la necesidad o el problema que el software busca resolver antes de mostrar la interfaz.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('12', 'El expositor distribuye adecuadamente el tiempo entre la introducción teórica, la demostración y la participación de los voluntarios.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('13', 'El expositor invita a los voluntarios de forma motivadora y explica con precisión qué rol van a desempeñar o qué tarea específica deben realizar.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('14', 'El expositor da instrucciones breves y directas al voluntario para guiar su interacción sin sesgar su experiencia de uso.');
INSERT INTO public.criterio (idcriterio, textocriterio) VALUES ('15', 'Mantiene una postura abierta, contacto visual directo con el público (y no solo fijado en la pantalla) y maneja el espacio de la exposición con seguridad.');

--
-- TOC entry 5140 (class 0 OID 30054)
-- Dependencies: 227
-- Data for Name: detalle_evaluacion; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('1', '1', '6', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('2', '1', '7', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('3', '1', '8', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('4', '1', '9', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('5', '1', '10', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('6', '2', '6', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('7', '2', '7', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('8', '2', '8', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('9', '2', '9', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('10', '2', '10', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('11', '3', '6', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('12', '3', '7', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('13', '3', '8', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('14', '3', '9', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('15', '3', '10', '2');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('16', '4', '6', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('17', '4', '7', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('18', '4', '8', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('19', '4', '9', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('20', '4', '10', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('21', '5', '11', '1');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('22', '5', '12', '2');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('23', '5', '13', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('24', '5', '14', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('25', '5', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('26', '6', '11', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('27', '6', '12', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('28', '6', '13', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('29', '6', '14', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('30', '6', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('31', '7', '11', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('32', '7', '12', '1');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('33', '7', '13', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('34', '7', '14', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('35', '7', '15', '2');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('36', '8', '11', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('37', '8', '12', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('38', '8', '13', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('39', '8', '14', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('40', '8', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('41', '9', '11', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('42', '9', '12', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('43', '9', '13', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('44', '9', '14', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('45', '9', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('46', '10', '11', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('47', '10', '12', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('48', '10', '13', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('49', '10', '14', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('50', '10', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('51', '11', '11', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('52', '11', '12', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('53', '11', '13', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('54', '11', '14', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('55', '11', '15', '5');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('56', '12', '11', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('57', '12', '12', '3');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('58', '12', '13', '4');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('59', '12', '14', '2');
INSERT INTO public.detalle_evaluacion (iddetalle, idevaluacion, idcriterio, calificacion) VALUES ('60', '12', '15', '3');

--
-- TOC entry 5142 (class 0 OID 30063)
-- Dependencies: 229
-- Data for Name: evaluacion; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('1', '2026-10-28 16:17:30.141013', '2026-10-28', '2026-10-28', 'no hablo', 't', '18', '10', '2');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('2', '2026-10-28 16:30:56.038795', '2026-10-28', '2026-10-28', '.', 't', '20', '9', '2');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('3', '2026-10-28 16:50:23.011018', '2026-10-28', '2026-10-28', ',', 't', '24', '9', '2');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('4', '2026-10-28 17:25:26.640863', '2026-10-28', '2026-10-28', 'esta interesante', 't', '25', '10', '2');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('5', '2026-10-29 12:59:58.942494', '2026-10-29', '2026-10-29', '.', 't', '26', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('6', '2026-10-29 13:22:18.083679', '2026-10-29', '2026-10-29', 'domina bien el tema, buena presentación, explica bien.', 't', '28', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('7', '2026-10-29 13:23:49.557507', '2026-10-29', '2026-10-29', 'Muy bonito', 't', '30', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('8', '2026-10-29 13:26:57.593608', '2026-10-29', '2026-10-29', 'string "le sabe"', 't', '29', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('9', '2026-10-29 13:50:23.231334', '2026-10-29', '2026-10-29', 'muy buena actividad, que se repita!', 't', '31', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('10', '2026-10-29 13:50:51.153519', '2026-10-29', '2026-10-29', '.', 't', '31', '9', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('11', '2026-10-29 14:12:54.757218', '2026-10-29', '2026-10-29', 'falta de puntualidad', 't', '33', '8', '3');
INSERT INTO public.evaluacion (idevaluacion, fecha, inicio, fin, comentario, evaluado, idaprendiz, idinstructor, idtrimestre) VALUES ('12', '2026-10-29 14:25:11.050286', '2026-10-29', '2026-10-29', '.', 't', '34', '9', '3');

--
-- TOC entry 5144 (class 0 OID 30092)
-- Dependencies: 231
-- Data for Name: formulario_criterio; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('1', '5');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('1', '1');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('1', '2');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('1', '3');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('1', '4');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('2', '6');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('2', '7');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('2', '8');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('2', '9');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('2', '10');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('3', '11');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('3', '12');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('3', '13');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('3', '14');
INSERT INTO public.formulario_criterio (idformulario, idcriterio) VALUES ('3', '15');

--
-- TOC entry 5145 (class 0 OID 30097)
-- Dependencies: 232
-- Data for Name: formulario_evaluacion; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.formulario_evaluacion (idformulario, fecha_inicio, fecha_fin, estado, idadmin, fecha_creacion, idtrimestre) VALUES ('1', '2026-10-27', '2026-10-28', 't', '1', '2026-10-27 10:06:00.033587', '1');
INSERT INTO public.formulario_evaluacion (idformulario, fecha_inicio, fecha_fin, estado, idadmin, fecha_creacion, idtrimestre) VALUES ('2', '2026-10-28', '2026-10-29', 't', '1', '2026-10-28 15:50:20.386025', '2');
INSERT INTO public.formulario_evaluacion (idformulario, fecha_inicio, fecha_fin, estado, idadmin, fecha_creacion, idtrimestre) VALUES ('3', '2026-10-29', '2026-10-30', 't', '1', '2026-10-29 12:43:16.453329', '3');

--
-- TOC entry 5147 (class 0 OID 30109)
-- Dependencies: 234
-- Data for Name: instructor; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.instructor (idinstructor, nombres, apellidos, contrasena, foto_url, numdoc, idadmin, token_recuperacion, token_expiracion, planta_contrato, correo_personal, correo_sena) VALUES ('8', 'Jesús Alfonso', 'Linero Valles', 'instructor1024604469', NULL, '1024604469', '1', NULL, NULL, 'CONTRATISTA', 'alfonsojlinero@gmail.com', 'alfonsojlinero@hotmail.com');
INSERT INTO public.instructor (idinstructor, nombres, apellidos, contrasena, foto_url, numdoc, idadmin, token_recuperacion, token_expiracion, planta_contrato, correo_personal, correo_sena) VALUES ('9', 'Harol Steven', 'Campos Perea', 'instructor1023377746', NULL, '1023377746', '1', NULL, NULL, 'CONTRATISTA', 'haroloblea112@gmail.com', NULL);
INSERT INTO public.instructor (idinstructor, nombres, apellidos, contrasena, foto_url, numdoc, idadmin, token_recuperacion, token_expiracion, planta_contrato, correo_personal, correo_sena) VALUES ('10', 'Johan Stiven', 'Suárez Urrego', 'instructor1014191750', NULL, '1014191750', '1', NULL, NULL, 'CONTRATISTA', 'johanstivensuarez321@gmail.com', NULL);

--
-- TOC entry 5149 (class 0 OID 30132)
-- Dependencies: 236
-- Data for Name: trimestre; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.trimestre (idtrimestre, nombretrimestre, fechainicio, fechafin, estado) VALUES ('1', 'Martes 27', '2026-10-27', '2026-10-28', 'f');
INSERT INTO public.trimestre (idtrimestre, nombretrimestre, fechainicio, fechafin, estado) VALUES ('2', 'Miércoles 28', '2026-10-28', '2026-10-29', 'f');
INSERT INTO public.trimestre (idtrimestre, nombretrimestre, fechainicio, fechafin, estado) VALUES ('3', 'Jueves 29', '2026-10-29', '2026-10-30', 't');

--
-- TOC entry 5165 (class 0 OID 0)
-- Dependencies: 220
-- Name: administracion_idadmin_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.administracion_idadmin_seq', 1, true);

--
-- TOC entry 5166 (class 0 OID 0)
-- Dependencies: 222
-- Name: aprendiz_idaprendiz_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.aprendiz_idaprendiz_seq', 39, true);

--
-- TOC entry 5167 (class 0 OID 0)
-- Dependencies: 224
-- Name: asignacion_instructor_idasignacion_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.asignacion_instructor_idasignacion_seq', 6, true);

--
-- TOC entry 5168 (class 0 OID 0)
-- Dependencies: 226
-- Name: criterio_idcriterio_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.criterio_idcriterio_seq', 15, true);

--
-- TOC entry 5169 (class 0 OID 0)
-- Dependencies: 228
-- Name: detalle_evaluacion_iddetalle_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.detalle_evaluacion_iddetalle_seq', 60, true);

--
-- TOC entry 5170 (class 0 OID 0)
-- Dependencies: 230
-- Name: evaluacion_idevaluacion_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.evaluacion_idevaluacion_seq', 12, true);

--
-- TOC entry 5171 (class 0 OID 0)
-- Dependencies: 233
-- Name: formulario_evaluacion_idformulario_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.formulario_evaluacion_idformulario_seq', 3, true);

--
-- TOC entry 5172 (class 0 OID 0)
-- Dependencies: 235
-- Name: instructor_idinstructor_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.instructor_idinstructor_seq', 10, true);

--
-- TOC entry 5173 (class 0 OID 0)
-- Dependencies: 237
-- Name: trimestre_idtrimestre_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.trimestre_idtrimestre_seq', 3, true);

--
-- TOC entry 4931 (class 2606 OID 30155)
-- Name: administracion administracion_correo_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_correo_key UNIQUE (correo);

--
-- TOC entry 4933 (class 2606 OID 30157)
-- Name: administracion administracion_nombreusuario_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_nombreusuario_key UNIQUE (nombreusuario);

--
-- TOC entry 4935 (class 2606 OID 30159)
-- Name: administracion administracion_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_numdoc_key UNIQUE (numdoc);

--
-- TOC entry 4937 (class 2606 OID 30161)
-- Name: administracion administracion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_pkey PRIMARY KEY (idadmin);

--
-- TOC entry 4939 (class 2606 OID 30163)
-- Name: aprendiz aprendiz_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_numdoc_key UNIQUE (numdoc);

--
-- TOC entry 4941 (class 2606 OID 30165)
-- Name: aprendiz aprendiz_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_pkey PRIMARY KEY (idaprendiz);

--
-- TOC entry 4945 (class 2606 OID 30167)
-- Name: asignacion_instructor asignacion_instructor_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_pkey PRIMARY KEY (idasignacion);

--
-- TOC entry 4950 (class 2606 OID 30175)
-- Name: criterio criterio_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.criterio
    ADD CONSTRAINT criterio_pkey PRIMARY KEY (idcriterio);

--
-- TOC entry 4952 (class 2606 OID 30179)
-- Name: detalle_evaluacion detalle_evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_pkey PRIMARY KEY (iddetalle);

--
-- TOC entry 4954 (class 2606 OID 30181)
-- Name: evaluacion evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_pkey PRIMARY KEY (idevaluacion);

--
-- TOC entry 4959 (class 2606 OID 30187)
-- Name: formulario_criterio formulario_criterio_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_pkey PRIMARY KEY (idformulario, idcriterio);

--
-- TOC entry 4961 (class 2606 OID 30189)
-- Name: formulario_evaluacion formulario_evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_pkey PRIMARY KEY (idformulario);

--
-- TOC entry 4965 (class 2606 OID 30193)
-- Name: instructor instructor_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_numdoc_key UNIQUE (numdoc);

--
-- TOC entry 4967 (class 2606 OID 30195)
-- Name: instructor instructor_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_pkey PRIMARY KEY (idinstructor);

--
-- TOC entry 4969 (class 2606 OID 30201)
-- Name: trimestre trimestre_nombretrimestre_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trimestre
    ADD CONSTRAINT trimestre_nombretrimestre_key UNIQUE (nombretrimestre);

--
-- TOC entry 4971 (class 2606 OID 30203)
-- Name: trimestre trimestre_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trimestre
    ADD CONSTRAINT trimestre_pkey PRIMARY KEY (idtrimestre);

--
-- TOC entry 4957 (class 2606 OID 30205)
-- Name: evaluacion uq_evaluacion_unica; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT uq_evaluacion_unica UNIQUE (idaprendiz, idinstructor, idtrimestre);

--
-- TOC entry 4948 (class 2606 OID 30394)
-- Name: asignacion_instructor uq_instructor_ficha_trimestre; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT uq_instructor_ficha_trimestre UNIQUE (idinstructor, numeroficha, idtrimestre);

--
-- TOC entry 4942 (class 1259 OID 30208)
-- Name: idx_aprendiz_estado; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_aprendiz_estado ON public.aprendiz USING btree (estado);

--
-- TOC entry 4943 (class 1259 OID 30209)
-- Name: idx_aprendiz_token_recuperacion; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_aprendiz_token_recuperacion ON public.aprendiz USING btree (token_recuperacion);

--
-- TOC entry 4946 (class 1259 OID 30395)
-- Name: idx_asignacion_numeroficha; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_asignacion_numeroficha ON public.asignacion_instructor USING btree (numeroficha);

--
-- TOC entry 4955 (class 1259 OID 30210)
-- Name: idx_evaluacion_aprendiz_trimestre; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_evaluacion_aprendiz_trimestre ON public.evaluacion USING btree (idaprendiz, idtrimestre);

--
-- TOC entry 4962 (class 1259 OID 30211)
-- Name: idx_formulario_evaluacion_trimestre; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_formulario_evaluacion_trimestre ON public.formulario_evaluacion USING btree (idtrimestre);

--
-- TOC entry 4963 (class 1259 OID 30212)
-- Name: idx_instructor_token_recuperacion; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_instructor_token_recuperacion ON public.instructor USING btree (token_recuperacion);

--
-- TOC entry 4972 (class 2606 OID 30213)
-- Name: aprendiz aprendiz_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

--
-- TOC entry 4973 (class 2606 OID 30233)
-- Name: asignacion_instructor asignacion_instructor_idinstructor_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_idinstructor_fkey FOREIGN KEY (idinstructor) REFERENCES public.instructor(idinstructor) ON DELETE CASCADE;

--
-- TOC entry 4974 (class 2606 OID 30238)
-- Name: asignacion_instructor asignacion_instructor_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre) ON DELETE CASCADE;

--
-- TOC entry 4975 (class 2606 OID 30258)
-- Name: detalle_evaluacion detalle_evaluacion_idcriterio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_idcriterio_fkey FOREIGN KEY (idcriterio) REFERENCES public.criterio(idcriterio);

--
-- TOC entry 4976 (class 2606 OID 30263)
-- Name: detalle_evaluacion detalle_evaluacion_idevaluacion_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_idevaluacion_fkey FOREIGN KEY (idevaluacion) REFERENCES public.evaluacion(idevaluacion) ON DELETE CASCADE;

--
-- TOC entry 4977 (class 2606 OID 30268)
-- Name: evaluacion evaluacion_idaprendiz_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idaprendiz_fkey FOREIGN KEY (idaprendiz) REFERENCES public.aprendiz(idaprendiz) ON DELETE CASCADE;

--
-- TOC entry 4978 (class 2606 OID 30273)
-- Name: evaluacion evaluacion_idinstructor_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idinstructor_fkey FOREIGN KEY (idinstructor) REFERENCES public.instructor(idinstructor) ON DELETE CASCADE;

--
-- TOC entry 4979 (class 2606 OID 30278)
-- Name: evaluacion evaluacion_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre);

--
-- TOC entry 4980 (class 2606 OID 30293)
-- Name: formulario_criterio formulario_criterio_idcriterio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_idcriterio_fkey FOREIGN KEY (idcriterio) REFERENCES public.criterio(idcriterio) ON DELETE CASCADE;

--
-- TOC entry 4981 (class 2606 OID 30298)
-- Name: formulario_criterio formulario_criterio_idformulario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_idformulario_fkey FOREIGN KEY (idformulario) REFERENCES public.formulario_evaluacion(idformulario) ON DELETE CASCADE;

--
-- TOC entry 4982 (class 2606 OID 30303)
-- Name: formulario_evaluacion formulario_evaluacion_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

--
-- TOC entry 4983 (class 2606 OID 30308)
-- Name: formulario_evaluacion formulario_evaluacion_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre) ON DELETE SET NULL;

--
-- TOC entry 4984 (class 2606 OID 30313)
-- Name: instructor instructor_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

-- Completed on 2026-11-12 09:24:37

--
-- PostgreSQL database dump complete
--

