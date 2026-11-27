import { useState } from "react";
import Modal from "./Modal";
import api from "../services/api";
import { inputClass, primaryButton } from "./ui";

function AddUserModal({ onClose, onSuccess }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [plan, setPlan] = useState("free");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    if (!name.trim() || !email.trim()) {
      setError("Please enter a name and email.");
      return;
    }
    setLoading(true);
    setError("");

    try {
      await api.post("/admin/users/", {
        name: name.trim(),
        email: email.trim(),
        password: password.trim() || "Password123!",
        role: "member",
        plan,
      });

      if (onSuccess) {
        await onSuccess();
      }
      onClose();
    } catch (err) {
      console.error("Create user error:", err);
      setError(
        err.response?.data?.error ||
          err.response?.data?.detail ||
          err.message ||
          "Could not create user account."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <Modal title="Add user" onClose={onClose}>
      {error && (
        <div className="mb-4 text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
          {error}
        </div>
      )}
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="new-name" className="block text-sm font-medium text-gray-700 mb-1">
            Full name
          </label>
          <input
            id="new-name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className={inputClass}
            placeholder="John Doe"
          />
        </div>
        <div>
          <label htmlFor="new-email" className="block text-sm font-medium text-gray-700 mb-1">
            Email
          </label>
          <input
            id="new-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className={inputClass}
            placeholder="user@example.com"
          />
        </div>
        <div>
          <label htmlFor="new-password" className="block text-sm font-medium text-gray-700 mb-1">
            Temporary password
          </label>
          <input
            id="new-password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className={inputClass}
            placeholder="Defaults to Password123!"
          />
        </div>
        <div>
          <label htmlFor="new-plan" className="block text-sm font-medium text-gray-700 mb-1">
            Subscription plan
          </label>
          <select
            id="new-plan"
            value={plan}
            onChange={(e) => setPlan(e.target.value)}
            className={inputClass}
          >
            <option value="free">Free</option>
            <option value="pro">Pro</option>
            <option value="team">Team</option>
          </select>
        </div>
        <button
          type="submit"
          disabled={loading}
          className={`w-full ${primaryButton} disabled:opacity-50`}
        >
          {loading ? "Creating..." : "Create account"}
        </button>
      </form>
    </Modal>
  );
}

export default AddUserModal;
