"use client";

import { ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/fields";
import { api } from "@/lib/api";
import { cn } from "@/lib/format";
import type { FeedbackRating, FeedbackReason } from "@/lib/types";

const REASONS: { id: FeedbackReason; label: string }[] = [
  { id: "incorrect", label: "Incorrect" },
  { id: "incomplete", label: "Incomplete" },
  { id: "not_relevant", label: "Not relevant" },
];

// Javob ostidagi 👍 / 👎. Baho darhol yuboriladi; 👎 bo'lsa, sabab ham so'raladi (ixtiyoriy)
export function FeedbackBar({ traceId }: { traceId: string }) {
  const [rating, setRating] = useState<FeedbackRating | null>(null);
  const [reason, setReason] = useState<FeedbackReason | null>(null);
  const [comment, setComment] = useState("");
  const [detailsSent, setDetailsSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Tugma faqat backend qabul qilgandan keyin "bosilgan" bo'ladi
  async function send(next: FeedbackRating, withDetails = false) {
    setSending(true);
    setError(null);
    try {
      await api.feedback({ trace_id: traceId, rating: next, ...(withDetails && { reason, comment }) });
      setRating(next);
      setDetailsSent(withDetails);
      if (!withDetails) {
        setReason(null);
        setComment("");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSending(false);
    }
  }

  const thumb = (value: FeedbackRating, label: string, Icon: typeof ThumbsUp) => (
    <button
      type="button"
      onClick={() => rating !== value && void send(value)}
      disabled={sending}
      aria-label={label}
      aria-pressed={rating === value}
      className={cn(
        "rounded-md p-2 transition-colors disabled:opacity-50",
        rating === value ? "bg-primary-soft text-primary" : "text-muted hover:bg-subtle hover:text-ink",
      )}
    >
      <Icon className="size-4" aria-hidden />
    </button>
  );

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1 text-xs text-muted">
        <span className="mr-1">Was this answer helpful?</span>
        {thumb("up", "Helpful", ThumbsUp)}
        {thumb("down", "Not helpful", ThumbsDown)}
        <span role="status">{rating && (rating === "up" || detailsSent) ? "Thanks for your feedback" : ""}</span>
      </div>

      {rating === "down" && !detailsSent && (
        <form
          className="flex flex-col gap-2 rounded-lg bg-subtle p-3"
          onSubmit={(event) => {
            event.preventDefault();
            void send("down", true);
          }}
        >
          <span className="text-xs text-muted">What was wrong? (optional)</span>
          <div className="flex flex-wrap gap-2">
            {REASONS.map((item) => (
              <button
                key={item.id}
                type="button"
                aria-pressed={reason === item.id}
                onClick={() => setReason(reason === item.id ? null : item.id)}
                className={cn(
                  "rounded-full border px-3 py-1 text-xs",
                  reason === item.id ? "border-primary bg-primary-soft text-primary" : "border-line bg-card text-ink",
                )}
              >
                {item.label}
              </button>
            ))}
          </div>
          <div className="flex gap-2">
            <Input value={comment} onChange={(event) => setComment(event.target.value)} maxLength={500} placeholder="Comment" aria-label="Comment" />
            <Button type="submit" variant="secondary" loading={sending} disabled={!reason && !comment.trim()}>Send</Button>
          </div>
        </form>
      )}

      {error && <p role="alert" className="text-xs text-danger">Feedback was not saved: {error}</p>}
    </div>
  );
}
