"use client";

import { useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { documents, extractError } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle2, Clock, FileText, Loader2, RefreshCw, Search,
  Trash2, Upload, XCircle, AlertCircle
} from "lucide-react";
import { toast } from "sonner";
import { formatDistanceToNow } from "date-fns";

const STATUS_CONFIG: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
  UPLOADED:   { color: "text-blue-500",  icon: <Clock className="w-3.5 h-3.5" />,        label: "Queued" },
  PROCESSING: { color: "text-yellow-500", icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />, label: "Processing" },
  PARSING:    { color: "text-yellow-500", icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />, label: "Parsing" },
  CHUNKING:   { color: "text-orange-500", icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />, label: "Chunking" },
  EMBEDDING:  { color: "text-orange-500", icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />, label: "Embedding" },
  INDEXED:    { color: "text-green-500",  icon: <CheckCircle2 className="w-3.5 h-3.5" />,  label: "Indexed" },
  FAILED:     { color: "text-red-500",    icon: <XCircle className="w-3.5 h-3.5" />,        label: "Failed" },
  CANCELLED:  { color: "text-muted-foreground", icon: <AlertCircle className="w-3.5 h-3.5" />, label: "Cancelled" },
};

function StatusBadge({ status }: { status: string }) {
  const cfg = STATUS_CONFIG[status] ?? STATUS_CONFIG.UPLOADED;
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-medium ${cfg.color}`}>
      {cfg.icon} {cfg.label}
    </span>
  );
}

function UploadDropzone({ workspaceId, onSuccess }: { workspaceId: string; onSuccess: () => void }) {
  const [uploading, setUploading] = useState(false);

  const onDrop = useCallback(async (accepted: File[]) => {
    if (!accepted.length) return;
    setUploading(true);
    let succeeded = 0;
    for (const file of accepted) {
      try {
        await documents.upload(file, workspaceId);
        succeeded++;
      } catch (err) {
        toast.error(`Failed to upload ${file.name}: ${extractError(err)}`);
      }
    }
    setUploading(false);
    if (succeeded > 0) {
      toast.success(`${succeeded} file${succeeded > 1 ? "s" : ""} uploaded`);
      onSuccess();
    }
  }, [workspaceId, onSuccess]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt", ".md"],
      "text/csv": [".csv"],
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
      "image/*": [".png", ".jpg", ".jpeg", ".webp"],
    },
    multiple: true,
  });

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
        isDragActive ? "border-primary bg-primary/5" : "border-border hover:border-primary/50 hover:bg-muted/30"
      }`}
    >
      <input {...getInputProps()} />
      <div className="flex flex-col items-center gap-3">
        {uploading ? (
          <Loader2 className="w-8 h-8 text-primary animate-spin" />
        ) : (
          <Upload className={`w-8 h-8 ${isDragActive ? "text-primary" : "text-muted-foreground"}`} />
        )}
        <div>
          <p className="font-medium text-sm">{isDragActive ? "Drop files here" : "Drag & drop or click to upload"}</p>
          <p className="text-xs text-muted-foreground mt-1">PDF, DOCX, TXT, MD, CSV, XLSX, PNG, JPG, WEBP · Max 100MB per file</p>
        </div>
      </div>
    </div>
  );
}

export default function DocumentsPage() {
  const { workspaceId } = useAuthStore();
  const wsId = workspaceId ?? "00000000-0000-0000-0000-000000000000";
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["documents", wsId, page],
    queryFn: () => documents.list(wsId, page),
    refetchInterval: 5000, // poll for status updates
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => documents.delete(id),
    onSuccess: () => { toast.success("Document deleted"); qc.invalidateQueries({ queryKey: ["documents"] }); },
    onError: (err) => toast.error(extractError(err)),
  });

  const reprocessMut = useMutation({
    mutationFn: (id: string) => documents.reprocess(id),
    onSuccess: () => { toast.success("Reprocessing started"); qc.invalidateQueries({ queryKey: ["documents"] }); },
    onError: (err) => toast.error(extractError(err)),
  });

  const filtered = data?.items?.filter((d: { name: string }) =>
    d.name.toLowerCase().includes(search.toLowerCase())
  ) ?? [];

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Documents</h1>
        <p className="text-muted-foreground mt-1">Upload and manage your document library</p>
      </div>

      <div className="mb-6">
        <UploadDropzone
          workspaceId={wsId}
          onSuccess={() => qc.invalidateQueries({ queryKey: ["documents"] })}
        />
      </div>

      {/* Search and filters */}
      <div className="flex items-center gap-3 mb-6">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-input bg-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <span className="text-sm text-muted-foreground">
          {data?.total ?? 0} document{data?.total !== 1 ? "s" : ""}
        </span>
      </div>

      {/* Documents table */}
      <div className="bg-card border border-border rounded-xl overflow-hidden">
        {isLoading ? (
          <div className="p-8 space-y-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="skeleton h-14 rounded-lg" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-16 text-center">
            <FileText className="w-10 h-10 text-muted-foreground mx-auto mb-3" />
            <p className="font-medium">No documents yet</p>
            <p className="text-sm text-muted-foreground">Upload your first document above</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="text-left p-4 font-medium">Name</th>
                <th className="text-left p-4 font-medium">Type</th>
                <th className="text-left p-4 font-medium">Status</th>
                <th className="text-left p-4 font-medium">Chunks</th>
                <th className="text-left p-4 font-medium">Uploaded</th>
                <th className="p-4" />
              </tr>
            </thead>
            <tbody>
              <AnimatePresence>
                {filtered.map((doc: {
                  id: string; name: string; file_type: string; status: string;
                  chunk_count: number; created_at: string; error_message?: string;
                }) => (
                  <motion.tr
                    key={doc.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="border-b border-border last:border-0 hover:bg-muted/30 transition-colors"
                  >
                    <td className="p-4">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-muted-foreground flex-shrink-0" />
                        <span className="font-medium truncate max-w-xs">{doc.name}</span>
                      </div>
                      {doc.error_message && (
                        <p className="text-xs text-destructive mt-0.5 pl-6">{doc.error_message}</p>
                      )}
                    </td>
                    <td className="p-4">
                      <span className="px-2 py-0.5 rounded-md bg-muted text-xs uppercase font-mono">
                        {doc.file_type}
                      </span>
                    </td>
                    <td className="p-4"><StatusBadge status={doc.status} /></td>
                    <td className="p-4">{doc.chunk_count.toLocaleString()}</td>
                    <td className="p-4 text-muted-foreground text-xs">
                      {formatDistanceToNow(new Date(doc.created_at), { addSuffix: true })}
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-1 justify-end">
                        {doc.status === "FAILED" && (
                          <button
                            onClick={() => reprocessMut.mutate(doc.id)}
                            className="p-1.5 rounded-lg hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
                            title="Reprocess"
                          >
                            <RefreshCw className="w-3.5 h-3.5" />
                          </button>
                        )}
                        <button
                          onClick={() => {
                            if (confirm("Delete this document?")) deleteMut.mutate(doc.id);
                          }}
                          className="p-1.5 rounded-lg hover:bg-destructive/10 text-muted-foreground hover:text-destructive transition-colors"
                          title="Delete"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </motion.tr>
                ))}
              </AnimatePresence>
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-muted-foreground">
            Showing {(page - 1) * data.page_size + 1}–{Math.min(page * data.page_size, data.total)} of {data.total}
          </p>
          <div className="flex gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1} className="px-3 py-1.5 rounded-lg border border-border text-sm disabled:opacity-50 hover:bg-muted">
              Previous
            </button>
            <button onClick={() => setPage((p) => p + 1)} disabled={page * data.page_size >= data.total} className="px-3 py-1.5 rounded-lg border border-border text-sm disabled:opacity-50 hover:bg-muted">
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
