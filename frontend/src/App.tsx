import { useCallback, useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  AlertCircle,
  ArrowUp,
  BookMarked,
  BookOpen,
  ExternalLink,
  Info,
  LoaderCircle,
  Moon,
  Power,
  RotateCcw,
  Search,
  ShieldCheck,
  Sun,
} from "lucide-react";

import "./App.css";
import {
  askQuestion,
  checkBackend,
  type AskResponse,
  type HealthResponse,
} from "./lib/api";

const BOOK_URL = "https://openstax.org/books/anatomy-and-physiology-2e";

const suggestedQuestions = [
  "What is the structure of a human cell?",
  "Explain the functions of the skeletal system.",
  "What are the four primary tissue types?",
  "How does the cardiovascular system work?",
];

type BackendStatus = "checking" | "online" | "offline" | "degraded";

function App() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [question, setQuestion] = useState("");
  const [submittedQuestion, setSubmittedQuestion] = useState("");
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>("checking");
  const [healthMessage, setHealthMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState<AskResponse | null>(null);
  const [requestError, setRequestError] = useState("");

  const applyHealth = useCallback((health: HealthResponse) => {
    setHealthMessage(health.message);
    setBackendStatus(
      health.status === "online" && health.ollama === "online"
        ? "online"
        : "degraded"
    );
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const health = await checkBackend();
      applyHealth(health);
      return health;
    } catch (error) {
      setBackendStatus("offline");
      setHealthMessage(
        error instanceof Error
          ? error.message
          : "The developer's laptop may be offline or disconnected."
      );
      return null;
    }
  }, [applyHealth]);

  useEffect(() => {
    let active = true;

    const check = async () => {
      try {
        const health = await checkBackend();
        if (active) applyHealth(health);
      } catch (error) {
        if (!active) return;
        setBackendStatus("offline");
        setHealthMessage(
          error instanceof Error
            ? error.message
            : "The backend could not be reached."
        );
      }
    };

    void check();
    const interval = window.setInterval(() => void check(), 10000);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [applyHealth]);

  const submitQuestion = async () => {
    const trimmed = question.trim();
    if (!trimmed || loading) return;

    setSubmittedQuestion(trimmed);
    setAnswer(null);
    setRequestError("");
    setLoading(true);

    try {
      const result = await askQuestion(trimmed);
      setAnswer(result);
    } catch (error) {
      setRequestError(
        error instanceof Error
          ? error.message
          : "Unable to generate an answer."
      );
      await refreshHealth();
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void submitQuestion();
  };

  const resetSearch = () => {
    setQuestion("");
    setSubmittedQuestion("");
    setAnswer(null);
    setRequestError("");
  };

  const selectSuggestion = (value: string) => {
    setQuestion(value);
    setSubmittedQuestion("");
    setAnswer(null);
    setRequestError("");
  };

  const toggleTheme = () => {
    setTheme((current) => (current === "light" ? "dark" : "light"));
  };

  if (backendStatus === "checking" || backendStatus === "offline") {
    return (
      <main className={`app ${theme}`}>
        <Header theme={theme} onToggleTheme={toggleTheme} />
        <section className="main-content">
          <Hero />
          <section className="offline-card" aria-live="polite">
            {backendStatus === "checking" ? (
              <>
                <LoaderCircle className="loading-icon" size={42} />
                <h2>Checking AI availability...</h2>
                <p>Connecting to the textbook assistant.</p>
              </>
            ) : (
              <>
                <div className="offline-heading">
                  <Power size={30} />
                  <h2>My Laptop is Currently Offline</h2>
                </div>
                <p>
                  The LLM backend is not reachable. The developer's laptop
                  may be switched off, disconnected, or the backend may have
                  stopped.
                </p>
                <img
                  className="offline-image"
                  src={`${import.meta.env.BASE_URL}laptop-server.webp`}
                  alt="Laptop used as the developer's AI server"
                />
                <div className="offline-information">
                  <Info size={18} />
                  <span>
                    The website remains accessible. AI features will return
                    when the laptop, backend and connection are online.
                  </span>
                </div>
                <button
                  className="retry-button"
                  onClick={() => {
                    setBackendStatus("checking");
                    void refreshHealth();
                  }}
                >
                  <RotateCcw size={16} />
                  Try Again
                </button>
                {healthMessage && (
                  <p className="offline-technical">{healthMessage}</p>
                )}
              </>
            )}
          </section>
          <AboutSection />
          <Footer />
        </section>
      </main>
    );
  }

  return (
    <main className={`app ${theme}`}>
      <Header theme={theme} onToggleTheme={toggleTheme} />

      <section className="main-content">
        <Hero />

        {backendStatus === "degraded" && (
          <div className="service-warning" role="status">
            <AlertCircle size={18} />
            <span>
              The backend is reachable, but the Qwen/Ollama service is not
              ready. {healthMessage}
            </span>
            <button onClick={() => void refreshHealth()}>Retry</button>
          </div>
        )}

        <section className="search-section">
          <form className="search-box" onSubmit={handleSubmit}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void submitQuestion();
                }
              }}
              placeholder="Ask a question about Anatomy and Physiology..."
              rows={2}
              aria-label="Enter your textbook question"
              disabled={loading || backendStatus !== "online"}
            />
            <div className="search-bottom">
              <span className="input-hint">
                Press Enter to ask · Shift + Enter for a new line
              </span>
              <button
                type="submit"
                className="send-button"
                disabled={
                  !question.trim() || loading || backendStatus !== "online"
                }
                aria-label="Submit question"
                title="Submit question"
              >
                {loading ? (
                  <LoaderCircle className="spin" size={20} />
                ) : (
                  <ArrowUp size={21} strokeWidth={2.3} />
                )}
              </button>
            </div>
          </form>
          <p className="search-caption">
            Ask questions related to the selected textbook.
          </p>
        </section>

        {submittedQuestion && (
          <section className="response-panel">
            <div className="response-heading">
              <div className="response-icon">
                <Search size={18} />
              </div>
              <div>
                <span className="response-label">YOUR QUESTION</span>
                <h2>{submittedQuestion}</h2>
              </div>
            </div>

            {loading && (
              <div className="connection-notice">
                <LoaderCircle className="spin" size={20} />
                <div>
                  <strong>Generating your explanation...</strong>
                  <p>
                    Retrieving relevant textbook passages and asking Qwen to
                    prepare your answer. This may take a little while.
                  </p>
                </div>
              </div>
            )}

            {requestError && (
              <div className="connection-notice error-notice">
                <AlertCircle size={20} />
                <div>
                  <strong>Unable to generate an answer</strong>
                  <p>{requestError}</p>
                </div>
              </div>
            )}

            {answer && (
              <>
                <article className="answer-body">
                  <div className="answer-title">
                    <BookOpen size={19} />
                    <h3>AI-generated explanation</h3>
                  </div>
                  <ReactMarkdown>{answer.answer}</ReactMarkdown>
                </article>

                <div className="sources-section">
                  <h3>Retrieved textbook sources</h3>
                  {answer.sources.length > 0 ? (
                    <div className="source-list">
                      {answer.sources.map((source) => (
                        <span className="source-chip" key={source.chunk_id}>
                          PDF page {source.page_number}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p>No matching textbook passages were returned.</p>
                  )}
                  <p>
                    Page references identify the textbook passages retrieved
                    for this answer.
                  </p>
                </div>
              </>
            )}

            <button
              className="reset-button"
              onClick={resetSearch}
              disabled={loading}
            >
              <RotateCcw size={15} />
              Ask another question
            </button>
          </section>
        )}

        {!submittedQuestion && (
          <section className="suggestions-section">
            <div className="section-heading">
              <span>EXPLORE THE TEXTBOOK</span>
            </div>
            <div className="suggestions-list">
              {suggestedQuestions.map((suggestion) => (
                <button
                  className="suggestion-item"
                  key={suggestion}
                  onClick={() => selectSuggestion(suggestion)}
                >
                  <span>{suggestion}</span>
                  <ArrowUp size={16} className="suggestion-arrow" />
                </button>
              ))}
            </div>
          </section>
        )}

        <AboutSection />
        <Footer />
      </section>
    </main>
  );
}

function Header({
  theme,
  onToggleTheme,
}: {
  theme: "light" | "dark";
  onToggleTheme: () => void;
}) {
  return (
    <header className="topbar">
      <a className="brand" href={import.meta.env.BASE_URL} aria-label="LLM home">
        <span className="brand-icon">
          <BookOpen size={21} strokeWidth={2} />
        </span>
        <span>LLM</span>
      </a>
      <div className="topbar-right">
        <a className="book-link" href={BOOK_URL} target="_blank" rel="noreferrer">
          <span>Open textbook</span>
          <ExternalLink size={14} />
        </a>
        <button
          className="theme-toggle"
          onClick={onToggleTheme}
          aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
        >
          {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
        </button>
      </div>
    </header>
  );
}

function Hero() {
  return (
    <div className="hero">
      <div className="book-symbol">
        <BookMarked size={27} strokeWidth={1.6} />
      </div>
      <div className="book-label">OPENSTAX TEXTBOOK ASSISTANT</div>
      <h1>Anatomy and Physiology 2e</h1>
      <p className="hero-description">
        Explore the human body through the concepts and explanations in your
        textbook.
      </p>
      <a
        className="textbook-reference"
        href={BOOK_URL}
        target="_blank"
        rel="noreferrer"
      >
        <span>Based on OpenStax · Anatomy and Physiology 2e</span>
        <ExternalLink size={14} />
      </a>
    </div>
  );
}

function AboutSection() {
  return (
    <section className="about-section">
      <div className="about-heading">
        <Info size={18} />
        <h2>About this project</h2>
      </div>
      <p>
        LLM is a textbook-based learning assistant powered by
        <strong> Retrieval-Augmented Generation (RAG).</strong> It retrieves
        relevant information from Anatomy and Physiology 2e and uses it to
        generate answers to your questions.
      </p>
      <p>
        This application is designed for questions related to the selected
        textbook. If relevant information cannot be found, it may explain that
        the question is outside the book's scope.
      </p>
      <div className="project-details">
        <div className="detail-item">
          <ShieldCheck size={17} />
          <span>Textbook-grounded responses</span>
        </div>
        <div className="detail-item">
          <BookOpen size={17} />
          <span>OpenStax learning resource</span>
        </div>
      </div>
      <a
        className="original-book-link"
        href={BOOK_URL}
        target="_blank"
        rel="noreferrer"
      >
        Read the original textbook
        <ExternalLink size={14} />
      </a>
    </section>
  );
}

function Footer() {
  return (
    <footer className="footer">
      <span>LLM · Textbook-based learning</span>
      <span>Built for educational exploration</span>
    </footer>
  );
}

export default App;
