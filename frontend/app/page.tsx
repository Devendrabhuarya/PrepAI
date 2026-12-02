"use client";

import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowRight, BookOpen, BrainCircuit, CheckCircle2, ChevronRight,
  CircleHelp, FileText, Flame, Gauge, GraduationCap, Layers3, LoaderCircle,
  MessageSquareText, Network, Plus, Send, ShieldCheck, Sparkles, Target, Upload,
  X, Zap,
} from "lucide-react";

type Topic = { name: string; description: string };
type Health = { status: string; app: string; llm_provider: string };
type Source = { source: string; page?: number | null; snippet: string };
type Question = { id: string; session_id: string; topic: string; question: string; difficulty: string; sources: Source[] };
type Material = { id: string; name: string; topic: string; chunk_count: number; created_at: string };
type TopicProgress = { topic: string; mastery: number; attempts: number; recent_scores: number[] };
type Progress = { total_attempts: number; average_score: number; topics: TopicProgress[] };
type Evaluation = {
  attempt_id: string; question_id: string; score: number; strengths: string[]; missing_concepts: string[];
  feedback: string; ideal_answer: string; citations: Source[]; next_action: string; topic_mastery: number;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const defaultTopics: Topic[] = [
  { name: "Operating Systems", description: "Processes, memory and scheduling" },
  { name: "Computer Networks", description: "TCP/IP, routing and protocols" },
  { name: "DBMS", description: "SQL, indexes and transactions" },
  { name: "Data Structures & Algorithms", description: "Complexity, trees and graphs" },
];

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, init);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try { const body = await response.json(); message = body.detail ?? message; } catch { /* use fallback */ }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

function prettyAction(action: string) {
  const labels: Record<string, string> = {
    targeted_review: "Review the concept, then retry",
    similar_difficulty: "Practise a similar question",
    increase_difficulty: "Move to a harder question",
    advanced_practice: "Continue with advanced practice",
  };
  return labels[action] ?? "Continue practising";
}

function topicIcon(name: string) {
  if (name.includes("Operating")) return <Layers3 size={19} />;
  if (name.includes("Networks")) return <Network size={19} />;
  if (name.includes("DBMS")) return <FileText size={19} />;
  return <BrainCircuit size={19} />;
}

export default function Home() {
  const [topics, setTopics] = useState<Topic[]>(defaultTopics);
  const [progress, setProgress] = useState<Progress>({ total_attempts: 0, average_score: 0, topics: [] });
  const [materials, setMaterials] = useState<Material[]>([]);
  const [selectedTopic, setSelectedTopic] = useState("Operating Systems");
  const [difficulty, setDifficulty] = useState("intermediate");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [answer, setAnswer] = useState("");
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [uploadTopic, setUploadTopic] = useState("Operating Systems");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "practice" | "library">("overview");
  const [apiOnline, setApiOnline] = useState(false);
  const [llmProvider, setLlmProvider] = useState("unknown");

  const refresh = useCallback(async () => {
    const [topicData, progressData, materialData, health] = await Promise.all([
      request<Topic[]>("/api/topics"), request<Progress>("/api/progress"), request<Material[]>("/api/materials"), request<Health>("/health"),
    ]);
    setTopics(topicData); setProgress(progressData); setMaterials(materialData); setLlmProvider(health.llm_provider); setApiOnline(true);
  }, []);

  useEffect(() => {
    refresh().catch((err: Error) => { setApiOnline(false); setError(`Backend unavailable: ${err.message}. Start the FastAPI server and refresh.`); });
  }, [refresh]);

  const currentMastery = useMemo(() => progress.topics.find((t) => t.topic === selectedTopic)?.mastery ?? 0.5, [progress, selectedTopic]);
  const weakTopics = useMemo(() => [...progress.topics].sort((a, b) => a.mastery - b.mastery).slice(0, 3), [progress.topics]);

  async function startPractice() {
    setBusy("start"); setError(null); setNotice(null); setEvaluation(null); setAnswer("");
    try {
      const q = await request<Question>("/api/sessions/start", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic: selectedTopic, difficulty }),
      });
      setQuestion(q); setSessionId(q.session_id); setActiveTab("practice");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not start practice."); }
    finally { setBusy(null); }
  }

  async function submitAnswer() {
    if (!question || !sessionId || !answer.trim()) return;
    setBusy("evaluate"); setError(null); setNotice(null);
    try {
      const result = await request<Evaluation>(`/api/sessions/${sessionId}/answer`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id, answer }),
      });
      setEvaluation(result); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not evaluate the answer."); }
    finally { setBusy(null); }
  }

  async function nextQuestion() {
    if (!sessionId) return;
    setBusy("next"); setError(null); setNotice(null);
    try {
      const q = await request<Question>(`/api/sessions/${sessionId}/next`, { method: "POST" });
      setQuestion(q); setAnswer(""); setEvaluation(null);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load the next question."); }
    finally { setBusy(null); }
  }

  async function uploadMaterial(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!file) { setError("Choose a PDF, TXT, or Markdown file first."); return; }
    setBusy("upload"); setError(null); setNotice(null);
    const form = new FormData(); form.append("file", file); form.append("topic", uploadTopic);
    try {
      const material = await request<Material>("/api/materials/upload", { method: "POST", body: form });
      setNotice(`Indexed ${material.name} into ${material.chunk_count} searchable chunks.`); setFile(null);
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Upload failed."); }
    finally { setBusy(null); }
  }

  async function deleteMaterial(id: string) {
    setBusy(`delete-${id}`); setError(null); setNotice(null);
    try { await request(`/api/materials/${id}`, { method: "DELETE" }); await refresh(); setNotice("Study material removed from the retrieval index."); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not remove material."); }
    finally { setBusy(null); }
  }

  const navItems = [
    { id: "overview", label: "Overview", icon: <Gauge size={18} /> },
    { id: "practice", label: "Practice room", icon: <MessageSquareText size={18} /> },
    { id: "library", label: "Knowledge library", icon: <BookOpen size={18} /> },
  ] as const;

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#top" onClick={() => setActiveTab("overview")}>
          <span className="brand-mark"><BrainCircuit size={22} /></span>
          <span><strong>PrepPilot</strong><small>AI INTERVIEW COACH</small></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navItems.map((item) => (
            <button key={item.id} className={`nav-item ${activeTab === item.id ? "active" : ""}`} onClick={() => setActiveTab(item.id)}>
              {item.icon}<span>{item.label}</span>{item.id === "practice" && <ChevronRight className="nav-chevron" size={15} />}
            </button>
          ))}
        </nav>
        <div className="sidebar-spacer" />
        <div className="sidebar-coach-card">
          <div className="coach-icon"><Sparkles size={18} /></div>
          <strong>Practice with purpose</strong>
          <p>Small, targeted sessions make weak concepts easier to spot.</p>
          <button onClick={() => setActiveTab("practice")}>Go to practice <ArrowRight size={14} /></button>
        </div>
        <div className="sidebar-footer"><span className={`status-dot ${apiOnline ? "online" : "offline"}`} />{apiOnline ? "API connected" : "API not connected"}<span className="version">MVP 0.1</span></div>
      </aside>

      <section className="main-panel" id="top">
        <header className="topbar">
          <div className="mobile-brand"><span className="brand-mark"><BrainCircuit size={20} /></span><strong>PrepPilot</strong></div>
          <div className="breadcrumb"><span>Workspace</span><ChevronRight size={14}/><strong>{navItems.find((n) => n.id === activeTab)?.label}</strong></div>
          <div className="topbar-right"><span className="mode-label"><span className={`status-dot ${apiOnline ? "online" : "offline"}`} />{!apiOnline ? "Waiting for API" : llmProvider === "openai" ? "LLM provider configured" : "Demo grading mode"}</span><div className="avatar">P</div></div>
        </header>

        <div className="content-wrap">
          {error && <div className="alert alert-error"><X size={17}/><span>{error}</span><button onClick={() => setError(null)} aria-label="Dismiss error"><X size={15}/></button></div>}
          {notice && <div className="alert alert-success"><CheckCircle2 size={17}/><span>{notice}</span><button onClick={() => setNotice(null)} aria-label="Dismiss notice"><X size={15}/></button></div>}

          {activeTab === "overview" && <>
            <section className="welcome-row">
              <div><div className="eyebrow"><Sparkles size={14}/> YOUR PERSONALIZED LEARNING SPACE</div><h1>Prepare smarter.<br/><span>Show what you know.</span></h1><p className="welcome-copy">Build interview confidence with focused practice, evidence-based feedback, and a learning path that adapts to you.</p>
                <div className="welcome-actions"><button className="button button-primary" onClick={() => setActiveTab("practice")}>Start a practice session <ArrowRight size={16}/></button><button className="button button-ghost" onClick={() => setActiveTab("library")}>Manage study materials</button></div>
              </div>
              <div className="welcome-art" aria-hidden="true"><div className="art-orbit orbit-one"/><div className="art-orbit orbit-two"/><div className="art-core"><BrainCircuit size={47}/></div><div className="art-chip chip-top"><Target size={16}/><span>Focus</span></div><div className="art-chip chip-right"><Zap size={16}/><span>Adapt</span></div><div className="art-chip chip-bottom"><BookOpen size={16}/><span>Learn</span></div></div>
            </section>

            <div className="section-heading"><div><h2>Your progress at a glance</h2><p>Insights from your saved practice attempts</p></div><span className="live-pill"><span className="status-dot online"/> LIVE SUMMARY</span></div>
            <div className="stats-grid">
              <article className="stat-card"><div className="stat-top"><span className="stat-icon lavender"><MessageSquareText size={19}/></span><span className="stat-caption">ALL TIME</span></div><div className="stat-value">{progress.total_attempts}</div><div className="stat-label">Questions attempted</div><div className="stat-foot"><Activity size={14}/> Keep your practice consistent</div></article>
              <article className="stat-card"><div className="stat-top"><span className="stat-icon mint"><Target size={19}/></span><span className="stat-caption">OUT OF 10</span></div><div className="stat-value">{progress.total_attempts ? progress.average_score.toFixed(1) : "—"}<small>{progress.total_attempts ? "/10" : ""}</small></div><div className="stat-label">Average answer score</div><div className="stat-foot"><CheckCircle2 size={14}/> Based on your evaluations</div></article>
              <article className="stat-card"><div className="stat-top"><span className="stat-icon peach"><Flame size={19}/></span><span className="stat-caption">TOPIC COVERAGE</span></div><div className="stat-value">{progress.topics.length}<small>/{topics.length}</small></div><div className="stat-label">Topics with activity</div><div className="stat-foot"><BookOpen size={14}/> Practice across subjects</div></article>
            </div>

            <div className="dashboard-grid">
              <section className="panel topic-panel"><div className="panel-heading"><div><h3>Choose your next focus</h3><p>Select a topic to begin or resume practice</p></div><span className="panel-icon"><Target size={18}/></span></div>
                <div className="topic-list">{topics.map((topic) => { const item = progress.topics.find((p) => p.topic === topic.name); const mastery = item?.mastery ?? 0; return <button key={topic.name} className={`topic-row ${selectedTopic === topic.name ? "selected" : ""}`} onClick={() => { setSelectedTopic(topic.name); setUploadTopic(topic.name); }}><span className="topic-symbol">{topicIcon(topic.name)}</span><span className="topic-main"><strong>{topic.name}</strong><small>{topic.description}</small><span className="mini-progress"><span style={{ width: `${Math.round(mastery * 100)}%` }}/></span></span><span className="topic-score">{item ? `${Math.round(mastery * 100)}%` : "New"}</span><ChevronRight size={16} className="topic-arrow"/></button>; })}</div>
                <div className="panel-bottom"><span>Selected: <strong>{selectedTopic}</strong></span><button className="text-button" onClick={() => setActiveTab("practice")}>Configure session <ArrowRight size={14}/></button></div>
              </section>

              <section className="panel recommendation-panel"><div className="panel-heading"><div><h3>Recommended next steps</h3><p>Based on current topic mastery</p></div><span className="panel-icon purple"><Sparkles size={18}/></span></div>
                {weakTopics.length ? <div className="recommendation-list">{weakTopics.map((t, i) => <div className="recommendation-row" key={t.topic}><span className={`recommendation-number number-${i + 1}`}>0{i + 1}</span><div className="recommendation-main"><strong>{t.topic}</strong><small>{t.attempts} attempt{t.attempts === 1 ? "" : "s"} · {Math.round(t.mastery * 100)}% estimated mastery</small></div><button title={`Practice ${t.topic}`} onClick={() => { setSelectedTopic(t.topic); setActiveTab("practice"); }}><ArrowRight size={15}/></button></div>)}</div> : <div className="empty-recommendation"><div className="empty-icon"><GraduationCap size={26}/></div><strong>Your learning path starts here</strong><p>Complete your first question to generate personalized recommendations.</p><button className="button button-secondary" onClick={() => setActiveTab("practice")}>Try your first question</button></div>}
                <div className="recommendation-foot"><ShieldCheck size={15}/> Scores are estimates, not formal assessments.</div>
              </section>
            </div>
          </>}

          {activeTab === "practice" && <section className="practice-page">
            <div className="page-intro"><div className="eyebrow"><GraduationCap size={14}/> PRACTICE ROOM</div><h1>Make every answer count.</h1><p>Answer technical questions, review evidence-backed feedback, and practise at a suitable level.</p></div>
            {!question ? <div className="panel setup-panel"><div className="setup-title"><span className="setup-icon"><BrainCircuit size={22}/></span><div><h2>Set up your session</h2><p>Choose a topic and starting difficulty.</p></div></div><div className="form-grid"><label>Interview topic<select value={selectedTopic} onChange={(e) => setSelectedTopic(e.target.value)}>{topics.map((t) => <option key={t.name} value={t.name}>{t.name}</option>)}</select></label><label>Starting difficulty<select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label></div><div className="session-note"><Sparkles size={17}/><div><strong>Adaptive practice is enabled</strong><p>After your first answer, PrepPilot will use your result and topic history to recommend the next step.</p></div></div><button className="button button-primary start-button" onClick={startPractice} disabled={!!busy}>{busy === "start" ? <LoaderCircle className="spin" size={17}/> : <Zap size={17}/>} {busy === "start" ? "Preparing question…" : "Start session"}</button></div> : <div className="practice-layout"><div className="practice-main"><div className="question-card panel"><div className="question-meta"><span className="question-index"><CircleHelp size={15}/> TECHNICAL QUESTION</span><span className={`difficulty difficulty-${question.difficulty}`}>{question.difficulty}</span></div><div className="question-topic">{topicIcon(question.topic)}<span>{question.topic}</span></div><h2>{question.question}</h2><p className="answer-hint">Explain your reasoning as you would in a real interview. Specific technical details matter more than answer length.</p><label className="answer-label" htmlFor="candidate-answer">Your answer</label><textarea id="candidate-answer" className="answer-input" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Structure your answer, explain the key concepts, and include an example when useful…" disabled={!!evaluation}/><div className="answer-footer"><span>{answer.trim().length} characters</span>{evaluation ? <span className="submitted-label"><CheckCircle2 size={14}/> Answer evaluated</span> : <span>Be clear and specific</span>}</div>{!evaluation ? <button className="button button-primary submit-button" onClick={submitAnswer} disabled={!answer.trim() || !!busy}>{busy === "evaluate" ? <LoaderCircle className="spin" size={17}/> : <Send size={16}/>} {busy === "evaluate" ? "Evaluating answer…" : "Submit answer"}</button> : <button className="button button-primary submit-button" onClick={nextQuestion} disabled={!!busy}>{busy === "next" ? <LoaderCircle className="spin" size={17}/> : <ArrowRight size={16}/>} {busy === "next" ? "Finding next question…" : "Next adaptive question"}</button>}</div>
              {evaluation && <div className="panel evaluation-card"><div className="evaluation-header"><div><span className="eyebrow"><Sparkles size={13}/> AI FEEDBACK</span><h2>Here's how you did</h2></div><div className={`score-circle ${evaluation.score >= 8 ? "score-high" : evaluation.score >= 6 ? "score-mid" : "score-low"}`}><strong>{evaluation.score}</strong><small>/10</small></div></div><p className="evaluation-feedback">{evaluation.feedback}</p><div className="feedback-columns"><div className="feedback-section"><h4><CheckCircle2 size={16}/> What you covered</h4>{evaluation.strengths.length ? <ul>{evaluation.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul> : <p className="muted">No strengths returned.</p>}</div><div className="feedback-section"><h4><Target size={16}/> Concepts to revisit</h4>{evaluation.missing_concepts.length ? <ul>{evaluation.missing_concepts.map((s, i) => <li key={i}>{s}</li>)}</ul> : <p className="muted">No rubric concepts were flagged as missing.</p>}</div></div><div className="ideal-answer"><h4><BookOpen size={16}/> Reference answer</h4><p>{evaluation.ideal_answer}</p></div>{evaluation.citations.length > 0 && <div className="citation-list"><h4>Retrieved study evidence</h4>{evaluation.citations.map((s, i) => <div key={`${s.source}-${s.page}-${i}`} className="citation-item"><FileText size={15}/><div><strong>{s.source}{s.page ? ` · p. ${s.page}` : ""}</strong><p>{s.snippet}</p></div></div>)}</div>}<div className="next-action-banner"><span className="next-action-icon"><Target size={18}/></span><div><small>RECOMMENDED NEXT STEP</small><strong>{prettyAction(evaluation.next_action)}</strong></div><span className="mastery-pill">{Math.round(evaluation.topic_mastery * 100)}% mastery</span></div></div>}
            </div><aside className="practice-aside"><div className="panel session-side-card"><h3>Session guide</h3><div className="guide-step current"><span>1</span><div><strong>Answer the question</strong><p>Use your own words.</p></div></div><div className={`guide-step ${evaluation ? "complete" : ""}`}><span>2</span><div><strong>Review feedback</strong><p>Check strengths and gaps.</p></div></div><div className={`guide-step ${evaluation ? "current" : ""}`}><span>3</span><div><strong>Adapt and continue</strong><p>Use the recommended next step.</p></div></div><div className="side-divider"/><div className="side-metric"><span>Selected topic</span><strong>{question.topic}</strong></div><div className="side-metric"><span>Current mastery</span><strong>{Math.round(currentMastery * 100)}%</strong></div><div className="side-progress"><span style={{ width: `${Math.round(currentMastery * 100)}%` }}/></div><button className="text-button full-width" onClick={() => { setQuestion(null); setSessionId(null); setEvaluation(null); setAnswer(""); }}>End session <X size={14}/></button></div><div className="panel source-side-card"><div className="source-heading"><BookOpen size={18}/><strong>Study sources</strong></div>{question.sources.length ? question.sources.map((s, i) => <div key={`${s.source}-${s.page}-${i}`} className="source-mini"><FileText size={15}/><div><strong>{s.source}</strong><small>{s.page ? `Page ${s.page}` : "Reference material"}</small></div></div>) : <p className="muted">No sources were retrieved for this question.</p>}<button className="text-button" onClick={() => setActiveTab("library")}>Manage library <ArrowRight size={14}/></button></div></aside></div>}
          </section>}

          {activeTab === "library" && <section className="library-page"><div className="page-intro"><div className="eyebrow"><BookOpen size={14}/> KNOWLEDGE LIBRARY</div><h1>Learn from your own materials.</h1><p>Upload study notes and PDFs. PrepPilot chunks the content, embeds it, and retrieves relevant passages for questions and feedback.</p></div><div className="library-grid"><section className="panel upload-panel"><div className="upload-title"><span className="upload-icon"><Upload size={21}/></span><div><h2>Add study material</h2><p>PDF, TXT, or Markdown · up to 25 MB</p></div></div><form onSubmit={uploadMaterial}><label>Associate material with<select value={uploadTopic} onChange={(e) => setUploadTopic(e.target.value)}>{topics.map((t) => <option value={t.name} key={t.name}>{t.name}</option>)}</select></label><label className="drop-zone"><input type="file" accept=".pdf,.txt,.md,.markdown" onChange={(e) => setFile(e.target.files?.[0] ?? null)}/><span className="drop-icon"><Upload size={23}/></span><strong>{file ? file.name : "Choose a file to upload"}</strong><small>{file ? `${(file.size / 1024).toFixed(1)} KB selected` : "or click to browse your computer"}</small></label><button className="button button-primary full-width" type="submit" disabled={!file || !!busy}>{busy === "upload" ? <LoaderCircle className="spin" size={17}/> : <Plus size={17}/>} {busy === "upload" ? "Indexing material…" : "Upload and index"}</button></form><div className="privacy-note"><ShieldCheck size={15}/><span>Files stay in the configured local backend storage. Do not upload secrets or sensitive personal records.</span></div></section><section className="panel indexed-panel"><div className="panel-heading"><div><h3>Indexed materials</h3><p>Uploaded documents currently in your search index</p></div><span className="index-count">{materials.length}</span></div>{materials.length ? <div className="materials-list">{materials.map((m) => <div className="material-row" key={m.id}><span className="material-icon"><FileText size={19}/></span><div className="material-info"><strong>{m.name}</strong><small>{m.topic} · {m.chunk_count} chunks · {new Date(m.created_at).toLocaleDateString()}</small></div><button className="icon-button danger-hover" title={`Delete ${m.name}`} onClick={() => deleteMaterial(m.id)} disabled={busy === `delete-${m.id}`}>{busy === `delete-${m.id}` ? <LoaderCircle className="spin" size={16}/> : <X size={16}/>}</button></div>)}</div> : <div className="empty-library"><div className="empty-icon"><BookOpen size={25}/></div><strong>No uploads yet</strong><p>The application also includes built-in notes for OS, Networks, DBMS, and DSA. Upload your own material to supplement them.</p></div>}<div className="seed-note"><Sparkles size={16}/><div><strong>Built-in study notes</strong><p>Bundled starter notes are indexed on first retrieval and are separate from uploaded materials.</p></div></div></section></div></section>}
          <footer className="app-footer"><span>PrepPilot AI <span className="footer-separator">·</span> Resume project MVP</span><span><span className={`status-dot ${apiOnline ? "online" : "offline"}`}/>{!apiOnline ? "Local API not connected" : llmProvider === "openai" ? "LLM provider configured" : "Demo mode · heuristic grading"}</span></footer>
        </div>
      </section>
    </main>
  );
}
