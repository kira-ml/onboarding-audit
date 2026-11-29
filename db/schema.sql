-- Onboarding Audit - PostgreSQL schema (schema only)
-- Generated from PostgreSQL 18.3 on 2026-11-29.
-- Source of truth: src/onboarding_audit/app/models.py + Alembic migrations.
-- The Streamlit Cloud demo does NOT use this schema; it is session-only.
--
--
-- PostgreSQL database dump
--


-- Dumped from database version 18.3
-- Dumped by pg_dump version 18.3

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: evaluation_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.evaluation_runs (
    id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    started_at timestamp with time zone,
    finished_at timestamp with time zone,
    duration_ms integer,
    status character varying(32) NOT NULL,
    source character varying(32) NOT NULL,
    log_name character varying(255),
    candidate_name character varying(255),
    log_sha256 character varying(64),
    candidate_sha256 character varying(64),
    config_name character varying(255) NOT NULL,
    capacity double precision NOT NULL,
    observation_assumption character varying(32) NOT NULL,
    propensity_model character varying(32) NOT NULL,
    reliability_boot integer NOT NULL,
    parameters json,
    n_rows integer,
    p0_n integer,
    observed_n integer,
    grade character varying(255),
    decision character varying(64),
    estimates json,
    reliability json,
    comparison json,
    result_json json,
    memo_md text,
    error text,
    CONSTRAINT ck_evaluation_runs_boot CHECK (((reliability_boot >= 1) AND (reliability_boot <= 2000))),
    CONSTRAINT ck_evaluation_runs_candidate_hash CHECK (((candidate_sha256 IS NULL) OR (length((candidate_sha256)::text) = 64))),
    CONSTRAINT ck_evaluation_runs_capacity CHECK (((capacity > (0)::double precision) AND (capacity <= (1)::double precision))),
    CONSTRAINT ck_evaluation_runs_duration CHECK (((duration_ms IS NULL) OR (duration_ms >= 0))),
    CONSTRAINT ck_evaluation_runs_log_hash CHECK (((log_sha256 IS NULL) OR (length((log_sha256)::text) = 64))),
    CONSTRAINT ck_evaluation_runs_observation CHECK (((observation_assumption)::text = ANY ((ARRAY['action'::character varying, 'outcome'::character varying, 'unknown'::character varying])::text[]))),
    CONSTRAINT ck_evaluation_runs_propensity CHECK (((propensity_model)::text = ANY ((ARRAY['action'::character varying, 'covariate'::character varying])::text[]))),
    CONSTRAINT ck_evaluation_runs_status CHECK (((status)::text = ANY ((ARRAY['queued'::character varying, 'running'::character varying, 'completed'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: run_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.run_events (
    id integer NOT NULL,
    run_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    level character varying(16) NOT NULL,
    message text NOT NULL,
    CONSTRAINT ck_run_events_level CHECK (((level)::text = ANY ((ARRAY['info'::character varying, 'warning'::character varying, 'error'::character varying])::text[])))
);


--
-- Name: run_events_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.run_events_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: run_events_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.run_events_id_seq OWNED BY public.run_events.id;


--
-- Name: run_events id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.run_events ALTER COLUMN id SET DEFAULT nextval('public.run_events_id_seq'::regclass);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: evaluation_runs evaluation_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evaluation_runs
    ADD CONSTRAINT evaluation_runs_pkey PRIMARY KEY (id);


--
-- Name: run_events run_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.run_events
    ADD CONSTRAINT run_events_pkey PRIMARY KEY (id);


--
-- Name: ix_evaluation_runs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_evaluation_runs_created_at ON public.evaluation_runs USING btree (created_at);


--
-- Name: ix_evaluation_runs_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_evaluation_runs_status ON public.evaluation_runs USING btree (status);


--
-- Name: ix_run_events_run_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_run_events_run_id ON public.run_events USING btree (run_id);


--
-- Name: run_events run_events_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.run_events
    ADD CONSTRAINT run_events_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.evaluation_runs(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--


