import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

function uuid(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
}
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  BarChart3,
  BookOpen,
  Bot,
  CheckCircle2,
  FileSearch,
  Files,
  LogOut,
  Menu,
  Moon,
  Plus,
  Search,
  Send,
  Settings,
  Sparkles,
  Sun,
  Trash2,
  UploadCloud,
  UserCircle,
  X
} from "lucide-react";
import { api, streamChat, getAIHealth } from "../lib/api";
import { useAppStore } from "../stores/appStore";
import { Chat, Citation, Collection, Document, Message, SearchResult, WebSource } from "../types/api";
import { Button } from "../components/ui/Button";
import { Panel } from "../components/ui/Panel";

type View = "chat" | "upload" | "search" | "analytics" | "profile";

function useCollections() {
  return useQuery({
    queryKey: ["collections"],
    queryFn: async () => (await api.get<Collection[]>("/collections")).data
  });
}

function AuthScreen() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("founder@acme.ai");
  const [password, setPassword] = useState("enterprise123");
  const [fullName, setFullName] = useState("AI Builder");
  const setToken = useAppStore((state) => state.setToken);
  const mutation = useMutation({
    mutationFn: async () => {
      const path = mode === "login" ? "/auth/login" : "/auth/register";
      const payload = mode === "login" ? { email, password } : { email, password, full_name: fullName };
      return (await api.post(path, payload)).data;
    },
    onSuccess: (data) => setToken(data.access_token)
  });

  return (
    <main className="min-h-screen bg-cloud text-ink dark:bg-ink dark:text-white">
      <section className="grid min-h-screen grid-cols-1 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="flex flex-col justify-between px-6 py-8 sm:px-12">
          <nav className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="grid h-10 w-10 place-items-center rounded-md bg-ink text-white dark:bg-white dark:text-ink">
                <Sparkles size={20} />
              </div>
              <span className="text-lg font-semibold">Aria</span>
            </div>
            <span className="rounded-full border border-line px-3 py-1 text-sm text-slate-600 dark:text-slate-300">Enterprise AI · Private Beta</span>
          </nav>
          <div className="max-w-3xl py-16">
            <motion.h1 initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="text-5xl font-semibold leading-tight sm:text-6xl">
              Your AI thinks with your knowledge.
            </motion.h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-600 dark:text-slate-300">
              Aria reasons across everything you've uploaded — answering questions, surfacing insights, and connecting ideas your team would otherwise miss.
            </p>
            <div className="mt-10 grid max-w-2xl grid-cols-1 gap-3 sm:grid-cols-3">
              {[
                ["Thinks in context", "Remembers your conversation and reasons across sources"],
                ["Grounded answers", "Every response is traceable to a real source and page"],
                ["Your private AI", "Isolated workspaces, JWT auth, enterprise-ready"]
              ].map(([title, body]) => (
                <Panel key={title} className="p-4">
                  <p className="font-medium">{title}</p>
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{body}</p>
                </Panel>
              ))}
            </div>
          </div>
          <div className="text-sm text-slate-500">Trusted by founders, researchers, and enterprise teams who need AI that actually knows their business.</div>
        </div>
        <div className="flex items-center justify-center border-l border-line px-6 py-10">
          <Panel className="w-full max-w-md p-6">
            <div className="mb-6">
              <p className="text-2xl font-semibold">{mode === "login" ? "Welcome back" : "Set up your workspace"}</p>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{mode === "login" ? "Your AI is ready when you are." : "Takes 10 seconds. Your knowledge stays private."}</p>
            </div>
            <form
              className="space-y-4"
              onSubmit={(event) => {
                event.preventDefault();
                mutation.mutate();
              }}
            >
              {mode === "register" && <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full name" />}
              <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" type="email" />
              <input className="input" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" type="password" />
              {mutation.isError && <p className="text-sm text-red-500">Authentication failed. Register first if this is a new workspace.</p>}
              <Button className="w-full" disabled={mutation.isPending}>{mutation.isPending ? "Working..." : mode === "login" ? "Sign in" : "Create account"}</Button>
            </form>
            <button className="mt-4 text-sm text-cobalt" onClick={() => setMode(mode === "login" ? "register" : "login")}>
              {mode === "login" ? "Need an account? Create one" : "Already have an account? Sign in"}
            </button>
          </Panel>
        </div>
      </section>
    </main>
  );
}

function Sidebar({ view, setView }: { view: View; setView: (view: View) => void }) {
  const queryClient = useQueryClient();
  const { data: collections = [] } = useCollections();
  const { data: chats = [] } = useQuery({ queryKey: ["chats"], queryFn: async () => (await api.get<Chat[]>("/chat")).data });
  const activeCollectionId = useAppStore((state) => state.activeCollectionId);
  const setActiveCollectionId = useAppStore((state) => state.setActiveCollectionId);
  const activeChatId = useAppStore((state) => state.activeChatId);
  const setActiveChatId = useAppStore((state) => state.setActiveChatId);
  const setToken = useAppStore((state) => state.setToken);
  const createCollection = useMutation({
    mutationFn: async () => (await api.post<Collection>("/collections", { name: `Workspace ${collections.length + 1}`, description: "Private AI knowledge space", color: "#1fb6a6" })).data,
    onSuccess: (collection) => {
      queryClient.invalidateQueries({ queryKey: ["collections"] });
      setActiveCollectionId(collection.id);
    }
  });

  useEffect(() => {
    if (!activeCollectionId && collections[0]) setActiveCollectionId(collections[0].id);
  }, [activeCollectionId, collections, setActiveCollectionId]);

  const nav = [
    ["chat", Bot, "Chat"],
    ["upload", UploadCloud, "Upload"],
    ["search", FileSearch, "Search"],
    ["analytics", BarChart3, "Analytics"],
    ["profile", Settings, "Profile"]
  ] as const;

  return (
    <aside className="flex h-full w-80 flex-col border-r border-line bg-white/75 p-4 backdrop-blur dark:bg-white/[0.04]">
      <div className="flex items-center gap-3 px-2 py-2">
        <div className="grid h-9 w-9 place-items-center rounded-md bg-ink text-white dark:bg-white dark:text-ink"><Sparkles size={18} /></div>
        <div>
          <p className="font-semibold">Aria</p>
          <p className="text-xs text-slate-500">AI Knowledge Copilot</p>
        </div>
      </div>
      <div className="mt-5 grid grid-cols-5 gap-1 rounded-lg border border-line p-1">
        {nav.map(([key, Icon, label]) => (
          <button key={key} title={label} onClick={() => setView(key)} className={`grid h-9 place-items-center rounded-md ${view === key ? "bg-ink text-white dark:bg-white dark:text-ink" : "text-slate-500 hover:bg-slate-100 dark:hover:bg-white/10"}`}>
            <Icon size={17} />
          </button>
        ))}
      </div>
      <div className="mt-6 flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Workspaces</p>
        <button title="Create collection" onClick={() => createCollection.mutate()} className="grid h-8 w-8 place-items-center rounded-md hover:bg-slate-100 dark:hover:bg-white/10"><Plus size={16} /></button>
      </div>
      <div className="mt-2 space-y-2">
        {collections.map((collection) => (
          <button key={collection.id} onClick={() => setActiveCollectionId(collection.id)} className={`w-full rounded-md border border-line p-3 text-left transition ${activeCollectionId === collection.id ? "bg-ink text-white dark:bg-white dark:text-ink" : "hover:bg-slate-100 dark:hover:bg-white/10"}`}>
            <div className="flex items-center justify-between">
              <span className="truncate font-medium">{collection.name}</span>
              <span className="text-xs opacity-70">{collection.document_count}</span>
            </div>
            <p className="mt-1 truncate text-xs opacity-70">{collection.description || "Private AI knowledge space"}</p>
          </button>
        ))}
      </div>
      <div className="mt-6 flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Conversations</p>
        <button title="New chat" onClick={() => setActiveChatId(null)} className="grid h-8 w-8 place-items-center rounded-md hover:bg-slate-100 dark:hover:bg-white/10"><Plus size={16} /></button>
      </div>
      <div className="scrollbar-thin mt-2 flex-1 space-y-1 overflow-y-auto">
        {chats.map((chat) => (
          <button key={chat.id} onClick={() => setActiveChatId(chat.id)} className={`w-full truncate rounded-md px-3 py-2 text-left text-sm ${activeChatId === chat.id ? "bg-cobalt text-white" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10"}`}>
            {chat.title}
          </button>
        ))}
      </div>
      <button onClick={() => setToken(null)} className="mt-4 flex items-center gap-2 rounded-md px-3 py-2 text-sm text-slate-500 hover:bg-slate-100 dark:hover:bg-white/10">
        <LogOut size={16} /> Sign out
      </button>
    </aside>
  );
}

function ChatView() {
  const queryClient = useQueryClient();
  const activeChatId = useAppStore((state) => state.activeChatId);
  const setActiveChatId = useAppStore((state) => state.setActiveChatId);
  const activeCollectionId = useAppStore((state) => state.activeCollectionId);
  const [input, setInput] = useState("");
  const [draftMessages, setDraftMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamMode, setStreamMode] = useState<"direct" | "retrieval" | "web_search" | null>(null);
  const [aiProvider, setAiProvider] = useState<string>("local");

  useEffect(() => {
    getAIHealth().then((h) => setAiProvider(h.provider));
  }, []);
  const listRef = useRef<HTMLDivElement>(null);
  const { data: savedMessages = [] } = useQuery({
    queryKey: ["messages", activeChatId],
    queryFn: async () => (activeChatId ? (await api.get<Message[]>(`/chat/${activeChatId}/messages`)).data : []),
    enabled: Boolean(activeChatId)
  });
  const messages = useMemo(() => {
    // Hydrate web_sources from retrieval_trace for saved messages
    const saved = savedMessages.map((m) => ({
      ...m,
      web_sources: m.web_sources?.length ? m.web_sources : ((m.retrieval_trace?.web_sources ?? []) as WebSource[]),
    }));
    return activeChatId ? saved.concat(draftMessages) : draftMessages;
  }, [savedMessages, draftMessages, activeChatId]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!input.trim() || isStreaming) return;
    const userMessage: Message = { id: uuid(), role: "user", content: input, citations: [], web_sources: [], retrieval_trace: {}, created_at: new Date().toISOString() };
    const assistantMessage: Message = { id: uuid(), role: "assistant", content: "", citations: [], web_sources: [], retrieval_trace: {}, created_at: new Date().toISOString() };
    setDraftMessages((items) => [...items, userMessage, assistantMessage]);
    const message = input;
    setInput("");
    setIsStreaming(true);
    await streamChat({ chat_id: activeChatId, collection_id: activeCollectionId, message }, (eventData) => {
      if (eventData.type === "meta") {
        setActiveChatId(eventData.chat_id);
        setStreamMode(eventData.mode ?? "direct");
        assistantMessage.citations = eventData.citations as Citation[];
        assistantMessage.web_sources = (eventData.web_sources ?? []) as WebSource[];
      }
      if (eventData.type === "token") {
        assistantMessage.content += eventData.token;
        setDraftMessages((items) => items.map((item) => (item.id === assistantMessage.id ? { ...assistantMessage } : item)));
      }
    });
    setIsStreaming(false);
    setStreamMode(null);
    setDraftMessages([]);
    queryClient.invalidateQueries({ queryKey: ["chats"] });
    queryClient.invalidateQueries({ queryKey: ["messages"] });
  }

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-line px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-slate-500">AI Knowledge Copilot</p>
            <h2 className="text-2xl font-semibold">What would you like to explore?</h2>
          </div>
          <div className="flex items-center gap-2">
            <span className={`rounded-full px-3 py-1 text-xs font-medium border ${
              aiProvider === "openai" ? "bg-green-500/10 text-green-600 border-green-500/20" :
              aiProvider === "groq"   ? "bg-purple-500/10 text-purple-600 border-purple-500/20" :
                                        "bg-slate-500/10 text-slate-500 border-slate-500/20"
            }`}>
              {aiProvider === "openai" ? "✦ OpenAI" : aiProvider === "groq" ? "✦ Groq AI" : "◎ Local"}
            </span>
            {isStreaming && (
              <span className={`rounded-full px-3 py-1 text-xs font-medium border animate-pulse ${
                streamMode === "retrieval"
                  ? "bg-cobalt/10 text-cobalt border-cobalt/20"
                  : streamMode === "web_search"
                  ? "bg-orange-500/10 text-orange-600 border-orange-500/20"
                  : "bg-accent/10 text-accent border-accent/20"
              }`}>
                {streamMode === "retrieval" ? "📚 Using your uploaded knowledge" : streamMode === "web_search" ? "🌐 Searching the web..." : "✦ AI Assistant"}
              </span>
            )}
          </div>
        </div>
      </header>
      <div ref={listRef} className="scrollbar-thin flex-1 space-y-5 overflow-y-auto px-6 py-6">
        {messages.length === 0 && (
          <div className="grid h-full place-items-center">
            <div className="max-w-xl text-center">
              <Bot className="mx-auto mb-4 text-cobalt" size={42} />
              <h3 className="text-3xl font-semibold">Start a conversation</h3>
              <p className="mt-3 text-slate-500">Ask anything — Aria reasons across your uploaded knowledge, remembers context, and cites exactly where each answer comes from.</p>
              <div className="mt-6 grid grid-cols-1 gap-2 sm:grid-cols-2 text-left">
                {[
                  "Summarize the key findings",
                  "What are the main risks?",
                  "Compare the approaches",
                  "Explain this in simple terms"
                ].map((suggestion) => (
                  <button key={suggestion} onClick={() => setInput(suggestion)} className="rounded-lg border border-line px-4 py-3 text-sm text-slate-600 hover:border-cobalt hover:text-cobalt dark:text-slate-300 transition text-left">
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
        {messages.map((message) => (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} key={message.id} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-3xl rounded-lg border border-line px-4 py-3 ${message.role === "user" ? "bg-ink text-white dark:bg-white dark:text-ink" : "bg-white/82 dark:bg-white/[0.06]"}`}>
              <p className="whitespace-pre-wrap leading-7">{message.content || "Thinking..."}</p>
              {/* Document citations */}
              {message.citations?.length > 0 && message.retrieval_trace?.retrieval === true && (
                <div className="mt-4 grid gap-2">
                  {message.citations.slice(0, 3).map((citation) => (
                    <div key={citation.chunk_id} className="rounded-md border border-line bg-white/60 p-3 text-sm text-slate-700 dark:bg-black/20 dark:text-slate-200">
                      <div className="flex items-center gap-2 font-medium"><BookOpen size={15} /> {citation.filename} · p.{citation.page_number}</div>
                      <p className="mt-1 line-clamp-2 text-xs opacity-75">{citation.evidence}</p>
                    </div>
                  ))}
                </div>
              )}
              {/* Web source citations */}
              {message.web_sources?.length > 0 && (
                <div className="mt-4 grid gap-2">
                  <p className="text-xs font-semibold text-orange-600 dark:text-orange-400 flex items-center gap-1">🌐 Web sources</p>
                  {message.web_sources.slice(0, 4).map((src, i) => (
                    <a key={i} href={src.url} target="_blank" rel="noopener noreferrer"
                      className="block rounded-md border border-orange-200/60 bg-orange-50/60 p-3 text-sm text-slate-700 hover:border-orange-400 transition dark:bg-orange-900/10 dark:text-slate-200 dark:border-orange-800/40">
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-medium line-clamp-1">{src.title || src.url}</span>
                        {src.published_date && <span className="shrink-0 text-xs text-slate-400">{src.published_date}</span>}
                      </div>
                      <p className="mt-1 line-clamp-2 text-xs opacity-70">{src.snippet}</p>
                      <p className="mt-1 text-xs text-orange-500 truncate">{src.url}</p>
                    </a>
                  ))}
                </div>
              )}
            </div>
          </motion.div>
        ))}
      </div>
      <form onSubmit={send} className="border-t border-line p-4">
        <div className="flex items-end gap-3 rounded-lg border border-line bg-white/80 p-2 dark:bg-white/[0.06]">
          <textarea className="min-h-12 flex-1 resize-none bg-transparent px-3 py-2 outline-none" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask anything — Aria will reason across your knowledge..." />
          <Button disabled={isStreaming} className="h-11 w-11 px-0" title="Send"><Send size={18} /></Button>
        </div>
      </form>
    </div>
  );
}

function UploadView() {
  const queryClient = useQueryClient();
  const activeCollectionId = useAppStore((state) => state.activeCollectionId);
  const [dragging, setDragging] = useState(false);
  const { data: documents = [] } = useQuery({
    queryKey: ["documents", activeCollectionId],
    queryFn: async () => (await api.get<Document[]>("/documents", { params: { collection_id: activeCollectionId } })).data,
    enabled: Boolean(activeCollectionId),
    refetchInterval: 2500
  });
  const upload = useMutation({
    mutationFn: async (files: FileList) => {
      const data = new FormData();
      Array.from(files).forEach((file) => data.append("files", file));
      return api.post("/documents/upload", data, { params: { collection_id: activeCollectionId } });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["collections"] });
    }
  });
  const onFiles = (files: FileList | null) => {
    if (files?.length) upload.mutate(files);
  };
  return (
    <div className="p-6">
      <div className="mb-6">
        <p className="text-sm text-slate-500">Knowledge sources</p>
        <h2 className="text-2xl font-semibold">Add sources to your workspace</h2>
      </div>
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          onFiles(e.dataTransfer.files);
        }}
        className={`grid min-h-64 cursor-pointer place-items-center rounded-lg border border-dashed p-8 text-center transition ${dragging ? "border-cobalt bg-cobalt/10" : "border-line bg-white/70 dark:bg-white/[0.05]"}`}
      >
        <input hidden type="file" accept="application/pdf" multiple onChange={(e) => onFiles(e.target.files)} />
        <div>
          <UploadCloud className="mx-auto mb-4" size={42} />
          <p className="text-xl font-semibold">Drop files to teach Aria</p>
          <p className="mt-2 text-slate-500">Upload PDFs and Aria will read, understand, and reason across them — ready to answer questions in seconds.</p>
          {upload.isPending && <p className="mt-4 text-sm text-cobalt">Processing your files...</p>}
        </div>
      </label>
      <div className="mt-6 grid gap-3">
        {documents.map((document) => (
          <Panel key={document.id} className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <Files size={20} />
              <div>
                <p className="font-medium">{document.filename}</p>
                <p className="text-sm text-slate-500">{document.page_count ? `${document.page_count} pages` : "Processing..."} · {(document.size_bytes / 1024 / 1024).toFixed(2)} MB</p>
              </div>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${document.status === "ready" ? "bg-accent/15 text-accent" : document.status === "failed" ? "bg-red-500/15 text-red-500" : "bg-cobalt/15 text-cobalt"}`}>{document.status}</span>
          </Panel>
        ))}
      </div>
    </div>
  );
}

function SearchView() {
  const activeCollectionId = useAppStore((state) => state.activeCollectionId);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const mutation = useMutation({
    mutationFn: async () => (await api.post<SearchResult[]>("/search", { query, collection_id: activeCollectionId, top_k: 8 })).data,
    onSuccess: setResults
  });
  return (
    <div className="p-6">
      <div className="mb-6">
        <p className="text-sm text-slate-500">Semantic search</p>
        <h2 className="text-2xl font-semibold">Search across your knowledge</h2>
      </div>
      <form onSubmit={(e) => { e.preventDefault(); mutation.mutate(); }} className="flex gap-3">
        <input className="input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search for ideas, facts, clauses, or insights..." />
        <Button><Search size={17} /> Search</Button>
      </form>
      <div className="mt-6 grid gap-3">
        {results.map((result) => (
          <Panel key={result.chunk_id} className="p-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="font-medium">{result.filename} · Page {result.page_number}</p>
                <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{result.highlights[0] || result.content}</p>
              </div>
              <span className="rounded-full border border-line px-3 py-1 text-xs">{result.confidence} · {result.score.toFixed(3)}</span>
            </div>
          </Panel>
        ))}
      </div>
    </div>
  );
}

function AnalyticsView() {
  const { data: collections = [] } = useCollections();
  const activeCollectionId = useAppStore((state) => state.activeCollectionId);
  const { data: documents = [] } = useQuery({
    queryKey: ["documents", activeCollectionId],
    queryFn: async () => (await api.get<Document[]>("/documents", { params: { collection_id: activeCollectionId } })).data,
    enabled: Boolean(activeCollectionId)
  });
  const ready = documents.filter((doc) => doc.status === "ready").length;
  return (
    <div className="p-6">
      <p className="text-sm text-slate-500">Analytics</p>
      <h2 className="text-2xl font-semibold">Workspace overview</h2>
      <div className="mt-6 grid gap-4 md:grid-cols-4">
        {[
          ["Workspaces", collections.length],
          ["Sources", documents.length],
          ["Ready", ready],
          ["Pages indexed", documents.reduce((sum, doc) => sum + doc.page_count, 0)]
        ].map(([label, value]) => (
          <Panel key={label} className="p-5">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="mt-3 text-3xl font-semibold">{value}</p>
          </Panel>
        ))}
      </div>
      <Panel className="mt-6 p-5">
        <p className="font-semibold">How Aria thinks</p>
        <div className="mt-4 grid gap-3 md:grid-cols-5">
          {["Read & parse", "Understand", "Index semantically", "Reason & retrieve", "Cite & respond"].map((step) => (
            <div key={step} className="flex items-center gap-2 rounded-md border border-line p-3 text-sm"><CheckCircle2 size={16} className="text-accent" /> {step}</div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function ProfileView() {
  return (
    <div className="p-6">
      <p className="text-sm text-slate-500">Profile</p>
      <h2 className="text-2xl font-semibold">Your AI workspace</h2>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <Panel className="p-5">
          <UserCircle size={32} />
          <p className="mt-3 font-semibold">Private & secure</p>
          <p className="mt-2 text-sm text-slate-500">Your knowledge never leaves your workspace. Isolated per account, authenticated end-to-end.</p>
        </Panel>
        <Panel className="p-5">
          <FileSearch size={32} />
          <p className="mt-3 font-semibold">Honest by design</p>
          <p className="mt-2 text-sm text-slate-500">Aria only answers from what it knows. When context is missing, it tells you — no hallucinations.</p>
        </Panel>
      </div>
    </div>
  );
}

export function App() {
  const token = useAppStore((state) => state.token);
  const theme = useAppStore((state) => state.theme);
  const toggleTheme = useAppStore((state) => state.toggleTheme);
  const [view, setView] = useState<View>("chat");
  const [mobileOpen, setMobileOpen] = useState(false);
  const page = useMemo(() => {
    if (view === "upload") return <UploadView />;
    if (view === "search") return <SearchView />;
    if (view === "analytics") return <AnalyticsView />;
    if (view === "profile") return <ProfileView />;
    return <ChatView />;
  }, [view]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  if (!token) return <AuthScreen />;

  return (
    <main className="h-screen overflow-hidden bg-cloud text-ink dark:bg-ink dark:text-white">
      <div className="flex h-full">
        <div className="hidden lg:block"><Sidebar view={view} setView={setView} /></div>
        {mobileOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <Sidebar view={view} setView={(next) => { setView(next); setMobileOpen(false); }} />
            <button className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} title="Close menu" />
          </div>
        )}
        <section className="flex min-w-0 flex-1 flex-col">
          <div className="flex h-14 items-center justify-between border-b border-line px-4 lg:justify-end">
            <button className="grid h-9 w-9 place-items-center rounded-md hover:bg-slate-100 dark:hover:bg-white/10 lg:hidden" onClick={() => setMobileOpen(true)} title="Open menu"><Menu size={18} /></button>
            <button className="grid h-9 w-9 place-items-center rounded-md hover:bg-slate-100 dark:hover:bg-white/10" onClick={toggleTheme} title="Toggle theme">
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            </button>
          </div>
          <div className="min-h-0 flex-1 overflow-hidden">{page}</div>
        </section>
      </div>
    </main>
  );
}

