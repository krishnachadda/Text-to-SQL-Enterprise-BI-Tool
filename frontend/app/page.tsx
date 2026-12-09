"use client";

import { useEffect, useState } from "react";
import { Send, Database, Loader2, LayoutDashboard, Settings, PieChart, Terminal, Upload } from "lucide-react";
import DataTable from "../components/DataTable";
import DataChart from "../components/DataChart";

type QueryResult = {
  error?: string;
  answer?: string;
  attempts?: number;
  generated_sql?: string;
  data?: Record<string, unknown>[] | null;
};

export default function BIDashboard() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const [uploadError, setUploadError] = useState(false);
  const [availableTables, setAvailableTables] = useState<string[]>([]);
  const [datasetTable, setDatasetTable] = useState("");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/tables")
      .then((response) => response.json())
      .then((data) => setAvailableTables(data.tables ?? []))
      .catch(() => setAvailableTables([]));
  }, []);

  const uploadCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadStatus("");
    setUploadError(false);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://127.0.0.1:8000/upload-csv", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "CSV upload failed.");
      setAvailableTables((tables) => tables.includes(data.table_name) ? tables : [...tables, data.table_name]);
      setDatasetTable(data.table_name);
      setUploadStatus(`Imported ${data.rows} rows into ${data.table_name}.`);
    } catch (error) {
      setUploadError(true);
      setUploadStatus(error instanceof Error ? error.message : "CSV upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const askDatabase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setResult(null);

    try {
      const res = await fetch("http://127.0.0.1:8000/generate-sql", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, table_name: datasetTable || null }),
      });
      const data = await res.json();
      setResult(data);
    } catch (error) {
      console.error("Failed to fetch:", error);
      setResult({ error: "Failed to connect to the backend." });
    } finally {
      setLoading(false);
    }
  };

  const resultData = result?.data ?? [];

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden font-sans">
      
      {/* SIDEBAR */}
      <aside className="w-20 bg-slate-900 flex flex-col items-center py-8 gap-8 border-r border-slate-800 shadow-2xl z-10">
        <div className="bg-blue-600 p-3 rounded-xl shadow-lg shadow-blue-500/20">
          <Database className="text-white" size={24} />
        </div>
        <nav className="flex flex-col gap-6 text-slate-400 mt-4">
          <button className="p-3 bg-slate-800 text-blue-400 rounded-xl transition-all"><LayoutDashboard size={22} /></button>
          <button className="p-3 hover:text-white hover:bg-slate-800 rounded-xl transition-all"><PieChart size={22} /></button>
          <button className="p-3 hover:text-white hover:bg-slate-800 rounded-xl transition-all"><Settings size={22} /></button>
        </nav>
      </aside>

      {/* MAIN CONTENT */}
      <main className="flex-1 flex flex-col h-full overflow-y-auto">
        
        {/* HEADER & SEARCH */}
        <header className="bg-white px-8 py-6 border-b sticky top-0 z-10 shadow-sm flex flex-col gap-4 lg:flex-row lg:justify-between lg:items-center">
          <div>
            <h1 className="text-2xl font-bold text-slate-800 tracking-tight">Agentic BI Workspace</h1>
            <p className="text-sm text-slate-500 mt-1 font-medium">Natural Language Data Modeling</p>
          </div>
          
          <div className="flex w-full flex-col gap-3 lg:w-1/2">
          <div className="flex items-center gap-3">
          <form onSubmit={askDatabase} className="flex-1 relative">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about your enterprise data..."
              className="w-full pl-5 pr-14 py-3.5 bg-slate-100 border-transparent rounded-full focus:bg-white focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 transition-all text-slate-700 font-medium shadow-inner"
            />
            <button
              type="submit"
              disabled={loading}
              className="absolute right-2 top-2 bottom-2 bg-blue-600 text-white px-4 rounded-full hover:bg-blue-700 disabled:opacity-50 transition-all flex items-center justify-center"
            >
              {loading ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
            </button>
          </form>
          <label className={`inline-flex shrink-0 cursor-pointer items-center gap-2 rounded-full border px-4 py-3 text-sm font-semibold transition-colors ${uploading ? "cursor-wait border-slate-200 text-slate-400" : "border-slate-300 text-slate-700 hover:border-blue-500 hover:text-blue-700"}`}>
            <Upload size={17} />
            <span>{uploading ? "Uploading" : "Add CSV"}</span>
            <input type="file" accept=".csv,text/csv" onChange={uploadCsv} disabled={uploading} className="sr-only" />
          </label>
          </div>
          {uploadStatus && <p role="status" className={`text-xs ${uploadError ? "text-red-600" : "text-emerald-700"}`}>{uploadStatus}</p>}
          <div className="flex items-center gap-2">
            <label htmlFor="dataset-table" className="text-xs font-semibold text-slate-500">Query dataset</label>
            <select
              id="dataset-table"
              value={datasetTable}
              onChange={(event) => setDatasetTable(event.target.value)}
              className="min-w-0 flex-1 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            >
              <option value="">All database tables</option>
              {availableTables.map((table) => <option key={table} value={table}>{table}</option>)}
            </select>
          </div>
          </div>
        </header>

        {/* DASHBOARD GRID */}
        <div className="p-8">
          {result && !result.error && (
            <div className="grid grid-cols-12 gap-6">
              
              {/* AI INSIGHT CARD (Full Width) */}
              {result.answer && (
                <div className="col-span-12 bg-gradient-to-r from-blue-700 to-indigo-800 rounded-2xl p-6 shadow-lg shadow-blue-900/10 flex items-start gap-4">
                  <div className="text-3xl">✨</div>
                  <div>
                    <h3 className="text-blue-200 text-sm font-bold uppercase tracking-wider mb-1">Agentic Analysis</h3>
                    <p className="text-white text-lg font-medium leading-relaxed">{result.answer}</p>
                  </div>
                </div>
              )}

              {/* CHART BOX (2/3 Width) */}
              <div className="col-span-12 lg:col-span-8 bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
                <div className="flex justify-between items-center mb-6">
                  <h3 className="font-bold text-slate-800 text-lg">Visual Analytics</h3>
                </div>
                <DataChart 
                  data={resultData.map((row) => {
                    const newRow = { ...row };
                    Object.keys(newRow).forEach(key => {
                      if (typeof newRow[key] === 'string' && !isNaN(Number(newRow[key]))) {
                        newRow[key] = Number(newRow[key]);
                      }
                    });
                    return newRow;
                  })} 
                />
              </div>

              {/* SQL TERMINAL BOX (1/3 Width) */}
              <div className="col-span-12 lg:col-span-4 bg-slate-900 rounded-2xl shadow-sm p-6 flex flex-col">
                <div className="flex justify-between items-center mb-4 pb-4 border-b border-slate-700">
                  <h3 className="font-bold text-white text-lg flex items-center gap-2">
                    <Terminal size={18} className="text-emerald-400"/> Generated SQL
                  </h3>
                  <span className="text-xs bg-emerald-500/20 text-emerald-400 px-3 py-1 rounded-full font-bold border border-emerald-500/30">
                    {result.attempts ?? 0} Attempt{(result.attempts ?? 0) > 1 ? "s" : ""}
                  </span>
                </div>
                <pre className="text-emerald-400 font-mono text-sm overflow-x-auto flex-1 leading-relaxed">
                  {result.generated_sql}
                </pre>
              </div>

              {/* DATA TABLE BOX (Full Width) */}
              <div className="col-span-12 bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
                <h3 className="font-bold text-slate-800 text-lg mb-6">Raw Data Output</h3>
                <DataTable data={resultData} />
              </div>

            </div>
          )}

          {result?.error && (
            <div className="bg-red-50 border border-red-200 p-6 rounded-2xl text-red-700 flex items-center gap-3 shadow-sm">
              <div className="h-10 w-10 bg-red-100 rounded-full flex items-center justify-center font-bold text-xl">!</div>
              <div>
                <h3 className="font-bold">Pipeline Error</h3>
                <p>{result.error}</p>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}