"use client";
import { useState } from "react";
import { request } from "@/lib/data";

export default function Contact() {
  const [state, setState] = useState("");
  async function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setState("Saving…");
    try {
      await request("/api/v1/contact", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      form.reset();
      setState("Your message was saved in the local admin inbox.");
    } catch (e) {
      setState(e instanceof Error ? e.message : "Please try again.");
    }
  }
  return (
    <div className="wrap view narrow">
      <div className="panel detail">
        <h1>Contact us</h1>
        <p>
          Report a vacancy or ask a question. Messages stay in the local admin inbox. Please leave out
          sensitive information.
        </p>
        <form className="fields mt-7" onSubmit={send}>
          <label>
            Email
            <input type="email" name="email" required maxLength={254} />
          </label>
          <label>
            Message
            <textarea name="message" rows={6} minLength={3} maxLength={2000} required />
          </label>
          <button className="btn primary justify-self-start" disabled={state === "Saving…"}>
            Submit message
          </button>
          <p role="status">{state}</p>
        </form>
      </div>
    </div>
  );
}
