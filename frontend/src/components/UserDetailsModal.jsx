import { useState, useEffect } from "react";
import Modal from "./Modal";
import StatusBadge from "./StatusBadge";
import api from "../services/api";
import { formatDate } from "../utils/format";
import { planNames } from "./PlansModal";

function UserDetailsModal({ user, onClose }) {
  const [userMeetings, setUserMeetings] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function fetchUserMeetings() {
      try {
        const res = await api.get("/admin/meetings/");
        const list = Array.isArray(res.data?.meetings)
          ? res.data.meetings
          : Array.isArray(res.data)
          ? res.data
          : [];
        if (!cancelled) {
          const userId = String(user.id || user._id || "");
          const filtered = list.filter(
            (m) =>
              String(m.userId || "") === userId ||
              String(m.ownerId || "") === userId
          );
          setUserMeetings(filtered);
        }
      } catch (err) {
        console.error("Error fetching user meetings:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    fetchUserMeetings();
    return () => {
      cancelled = true;
    };
  }, [user]);

  return (
    <Modal title={user.name || user.email} onClose={onClose}>
      <dl className="text-sm divide-y divide-gray-100">
        <Detail label="Email" value={user.email} />
        <Detail label="Role" value={<StatusBadge status={user.role || "member"} />} />
        <Detail label="Plan" value={planNames[user.plan || "free"]} />
        <Detail label="Status" value={<StatusBadge status={user.status || "active"} />} />
        <Detail label="Meetings" value={user.meetings ?? user.totalMeetings ?? 0} />
        <Detail
          label="Minutes processed"
          value={user.minutes ?? user.totalMinutesProcessed ?? 0}
        />
        <Detail label="Joined" value={formatDate(user.joined || user.createdAt)} />
        <Detail
          label="Last login"
          value={formatDate(user.lastLogin || user.lastLoginAt)}
        />
      </dl>

      <h3 className="font-medium text-gray-900 mt-5">Recent meetings</h3>
      {loading ? (
        <p className="text-sm text-gray-400 mt-2">Loading meetings...</p>
      ) : userMeetings.length === 0 ? (
        <p className="text-sm text-gray-500 mt-2">No meetings yet.</p>
      ) : (
        <ul className="mt-2 text-sm max-h-60 overflow-y-auto">
          {userMeetings.map((m) => (
            <li
              key={m.id || m._id}
              className="flex justify-between items-center py-2 border-t border-gray-100 first:border-t-0"
            >
              <span className="text-gray-900 truncate mr-2">
                {m.title}{" "}
                <span className="text-gray-400">
                  · {formatDate(m.date || m.createdAt)}
                </span>
              </span>
              <StatusBadge status={m.status} />
            </li>
          ))}
        </ul>
      )}
    </Modal>
  );
}

function Detail({ label, value }) {
  return (
    <div className="flex justify-between py-2">
      <dt className="text-gray-600">{label}</dt>
      <dd className="text-gray-900">{value}</dd>
    </div>
  );
}

export default UserDetailsModal;
