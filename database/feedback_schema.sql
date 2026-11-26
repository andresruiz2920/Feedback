-- FeedBack SENA - ESQUEMA de la base de datos (solo estructura, sin datos).
-- Lo aplica automaticamente backend/init_db.py durante el despliegue si la BD esta vacia.
--
-- PostgreSQL database dump
--

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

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
-- Name: tipoestadoaprendiz; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.tipoestadoaprendiz AS ENUM (
    'En formación',
    'Deserción'
);

--
-- Name: tipoident; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.tipoident AS ENUM (
    'CC',
    'TI',
    'CE',
    'PPT'
);

--
-- Name: tipomodalidad; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.tipomodalidad AS ENUM (
    'Presencial',
    'Virtual',
    'Mixta'
);

--
-- Name: tiponivelformacion; Type: TYPE; Schema: public; Owner: -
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
-- Name: administracion; Type: TABLE; Schema: public; Owner: -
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
-- Name: administracion_idadmin_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.administracion_idadmin_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: administracion_idadmin_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.administracion_idadmin_seq OWNED BY public.administracion.idadmin;

--
-- Name: aprendiz; Type: TABLE; Schema: public; Owner: -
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
-- Name: aprendiz_idaprendiz_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.aprendiz_idaprendiz_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: aprendiz_idaprendiz_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.aprendiz_idaprendiz_seq OWNED BY public.aprendiz.idaprendiz;

--
-- Name: asignacion_instructor; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.asignacion_instructor (
    idasignacion integer NOT NULL,
    idinstructor integer NOT NULL,
    idtrimestre integer NOT NULL,
    habilitado boolean DEFAULT true NOT NULL,
    numeroficha character varying(20) NOT NULL
);

--
-- Name: asignacion_instructor_idasignacion_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.asignacion_instructor_idasignacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: asignacion_instructor_idasignacion_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.asignacion_instructor_idasignacion_seq OWNED BY public.asignacion_instructor.idasignacion;

--
-- Name: criterio; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.criterio (
    idcriterio integer NOT NULL,
    textocriterio text NOT NULL
);

--
-- Name: criterio_idcriterio_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.criterio_idcriterio_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: criterio_idcriterio_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.criterio_idcriterio_seq OWNED BY public.criterio.idcriterio;

--
-- Name: detalle_evaluacion; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.detalle_evaluacion (
    iddetalle integer NOT NULL,
    idevaluacion integer NOT NULL,
    idcriterio integer NOT NULL,
    calificacion integer NOT NULL,
    CONSTRAINT detalle_evaluacion_calificacion_check CHECK (((calificacion >= 1) AND (calificacion <= 5)))
);

--
-- Name: detalle_evaluacion_iddetalle_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.detalle_evaluacion_iddetalle_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: detalle_evaluacion_iddetalle_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.detalle_evaluacion_iddetalle_seq OWNED BY public.detalle_evaluacion.iddetalle;

--
-- Name: evaluacion; Type: TABLE; Schema: public; Owner: -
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
-- Name: evaluacion_idevaluacion_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.evaluacion_idevaluacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: evaluacion_idevaluacion_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.evaluacion_idevaluacion_seq OWNED BY public.evaluacion.idevaluacion;

--
-- Name: formulario_criterio; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.formulario_criterio (
    idformulario integer NOT NULL,
    idcriterio integer NOT NULL
);

--
-- Name: formulario_evaluacion; Type: TABLE; Schema: public; Owner: -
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
-- Name: formulario_evaluacion_idformulario_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.formulario_evaluacion_idformulario_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: formulario_evaluacion_idformulario_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.formulario_evaluacion_idformulario_seq OWNED BY public.formulario_evaluacion.idformulario;

--
-- Name: instructor; Type: TABLE; Schema: public; Owner: -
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
-- Name: instructor_idinstructor_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.instructor_idinstructor_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: instructor_idinstructor_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.instructor_idinstructor_seq OWNED BY public.instructor.idinstructor;

--
-- Name: trimestre; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.trimestre (
    idtrimestre integer NOT NULL,
    nombretrimestre character varying(20) NOT NULL,
    fechainicio date NOT NULL,
    fechafin date NOT NULL,
    estado boolean DEFAULT true NOT NULL
);

--
-- Name: trimestre_idtrimestre_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.trimestre_idtrimestre_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

--
-- Name: trimestre_idtrimestre_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.trimestre_idtrimestre_seq OWNED BY public.trimestre.idtrimestre;

--
-- Name: administracion idadmin; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.administracion ALTER COLUMN idadmin SET DEFAULT nextval('public.administracion_idadmin_seq'::regclass);

--
-- Name: aprendiz idaprendiz; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.aprendiz ALTER COLUMN idaprendiz SET DEFAULT nextval('public.aprendiz_idaprendiz_seq'::regclass);

--
-- Name: asignacion_instructor idasignacion; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.asignacion_instructor ALTER COLUMN idasignacion SET DEFAULT nextval('public.asignacion_instructor_idasignacion_seq'::regclass);

--
-- Name: criterio idcriterio; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.criterio ALTER COLUMN idcriterio SET DEFAULT nextval('public.criterio_idcriterio_seq'::regclass);

--
-- Name: detalle_evaluacion iddetalle; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalle_evaluacion ALTER COLUMN iddetalle SET DEFAULT nextval('public.detalle_evaluacion_iddetalle_seq'::regclass);

--
-- Name: evaluacion idevaluacion; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion ALTER COLUMN idevaluacion SET DEFAULT nextval('public.evaluacion_idevaluacion_seq'::regclass);

--
-- Name: formulario_evaluacion idformulario; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_evaluacion ALTER COLUMN idformulario SET DEFAULT nextval('public.formulario_evaluacion_idformulario_seq'::regclass);

--
-- Name: instructor idinstructor; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.instructor ALTER COLUMN idinstructor SET DEFAULT nextval('public.instructor_idinstructor_seq'::regclass);

--
-- Name: trimestre idtrimestre; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trimestre ALTER COLUMN idtrimestre SET DEFAULT nextval('public.trimestre_idtrimestre_seq'::regclass);

--
-- Name: administracion administracion_correo_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_correo_key UNIQUE (correo);

--
-- Name: administracion administracion_nombreusuario_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_nombreusuario_key UNIQUE (nombreusuario);

--
-- Name: administracion administracion_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_numdoc_key UNIQUE (numdoc);

--
-- Name: administracion administracion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.administracion
    ADD CONSTRAINT administracion_pkey PRIMARY KEY (idadmin);

--
-- Name: aprendiz aprendiz_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_numdoc_key UNIQUE (numdoc);

--
-- Name: aprendiz aprendiz_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_pkey PRIMARY KEY (idaprendiz);

--
-- Name: asignacion_instructor asignacion_instructor_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_pkey PRIMARY KEY (idasignacion);

--
-- Name: criterio criterio_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.criterio
    ADD CONSTRAINT criterio_pkey PRIMARY KEY (idcriterio);

--
-- Name: detalle_evaluacion detalle_evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_pkey PRIMARY KEY (iddetalle);

--
-- Name: evaluacion evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_pkey PRIMARY KEY (idevaluacion);

--
-- Name: formulario_criterio formulario_criterio_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_pkey PRIMARY KEY (idformulario, idcriterio);

--
-- Name: formulario_evaluacion formulario_evaluacion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_pkey PRIMARY KEY (idformulario);

--
-- Name: instructor instructor_numdoc_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_numdoc_key UNIQUE (numdoc);

--
-- Name: instructor instructor_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_pkey PRIMARY KEY (idinstructor);

--
-- Name: trimestre trimestre_nombretrimestre_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trimestre
    ADD CONSTRAINT trimestre_nombretrimestre_key UNIQUE (nombretrimestre);

--
-- Name: trimestre trimestre_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trimestre
    ADD CONSTRAINT trimestre_pkey PRIMARY KEY (idtrimestre);

--
-- Name: evaluacion uq_evaluacion_unica; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT uq_evaluacion_unica UNIQUE (idaprendiz, idinstructor, idtrimestre);

--
-- Name: asignacion_instructor uq_instructor_ficha_trimestre; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT uq_instructor_ficha_trimestre UNIQUE (idinstructor, numeroficha, idtrimestre);

--
-- Name: idx_aprendiz_estado; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_aprendiz_estado ON public.aprendiz USING btree (estado);

--
-- Name: idx_aprendiz_token_recuperacion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_aprendiz_token_recuperacion ON public.aprendiz USING btree (token_recuperacion);

--
-- Name: idx_asignacion_numeroficha; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_asignacion_numeroficha ON public.asignacion_instructor USING btree (numeroficha);

--
-- Name: idx_evaluacion_aprendiz_trimestre; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_evaluacion_aprendiz_trimestre ON public.evaluacion USING btree (idaprendiz, idtrimestre);

--
-- Name: idx_formulario_evaluacion_trimestre; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_formulario_evaluacion_trimestre ON public.formulario_evaluacion USING btree (idtrimestre);

--
-- Name: idx_instructor_token_recuperacion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_instructor_token_recuperacion ON public.instructor USING btree (token_recuperacion);

--
-- Name: aprendiz aprendiz_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.aprendiz
    ADD CONSTRAINT aprendiz_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

--
-- Name: asignacion_instructor asignacion_instructor_idinstructor_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_idinstructor_fkey FOREIGN KEY (idinstructor) REFERENCES public.instructor(idinstructor) ON DELETE CASCADE;

--
-- Name: asignacion_instructor asignacion_instructor_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.asignacion_instructor
    ADD CONSTRAINT asignacion_instructor_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre) ON DELETE CASCADE;

--
-- Name: detalle_evaluacion detalle_evaluacion_idcriterio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_idcriterio_fkey FOREIGN KEY (idcriterio) REFERENCES public.criterio(idcriterio);

--
-- Name: detalle_evaluacion detalle_evaluacion_idevaluacion_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalle_evaluacion
    ADD CONSTRAINT detalle_evaluacion_idevaluacion_fkey FOREIGN KEY (idevaluacion) REFERENCES public.evaluacion(idevaluacion) ON DELETE CASCADE;

--
-- Name: evaluacion evaluacion_idaprendiz_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idaprendiz_fkey FOREIGN KEY (idaprendiz) REFERENCES public.aprendiz(idaprendiz) ON DELETE CASCADE;

--
-- Name: evaluacion evaluacion_idinstructor_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idinstructor_fkey FOREIGN KEY (idinstructor) REFERENCES public.instructor(idinstructor) ON DELETE CASCADE;

--
-- Name: evaluacion evaluacion_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluacion
    ADD CONSTRAINT evaluacion_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre);

--
-- Name: formulario_criterio formulario_criterio_idcriterio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_idcriterio_fkey FOREIGN KEY (idcriterio) REFERENCES public.criterio(idcriterio) ON DELETE CASCADE;

--
-- Name: formulario_criterio formulario_criterio_idformulario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_criterio
    ADD CONSTRAINT formulario_criterio_idformulario_fkey FOREIGN KEY (idformulario) REFERENCES public.formulario_evaluacion(idformulario) ON DELETE CASCADE;

--
-- Name: formulario_evaluacion formulario_evaluacion_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

--
-- Name: formulario_evaluacion formulario_evaluacion_idtrimestre_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.formulario_evaluacion
    ADD CONSTRAINT formulario_evaluacion_idtrimestre_fkey FOREIGN KEY (idtrimestre) REFERENCES public.trimestre(idtrimestre) ON DELETE SET NULL;

--
-- Name: instructor instructor_idadmin_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.instructor
    ADD CONSTRAINT instructor_idadmin_fkey FOREIGN KEY (idadmin) REFERENCES public.administracion(idadmin);

--
-- PostgreSQL database dump complete
--

