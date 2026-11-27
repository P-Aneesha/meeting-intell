import { useEffect, useState, useCallback } from "react";
import DashboardLayout from "../../layouts/DashboardLayout";
import StatCard from "../../components/StatCard";
import QuickActions from "../../components/QuickActions";
import api from "../../services/api";
import { formatDate, formatNumber } from "../../utils/format";

const dayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function getLast7DaysData(meetings) {
  const result = [];
  const now = new Date();
  for (let i = 6; i >= 0; i--) {
    const d = new Date(now);
    d.setDate(d.getDate() - i);
    const key = d.toISOString().slice(0, 10);
    const count = meetings.filter((m) => {
      const mDate = (m.date || m.createdAt || "").slice(0, 10);
      return mDate === key;
    }).length;
    result.push({ day: dayNames[d.getDay()], count });
  }
  return result;
}

function AdminDashboard() {
  const [stats, setStats] = useState({
    totalUsers: 0,
    activeUsers: 0,
    totalMeetings: 0,
    successful: 0,
    failed: 0,
    processing: 0,
    audioHours: 0,
  });
  const [today, setToday] = useState({
    newUsers: 0,
    meetings: 0,
    successful: 0,
    failed: 0,
    audioHours: 0,
    aiRequests: 0,
  });
  const [meetings, setMeetings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reprocessingId, setReprocessingId] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      const [dashRes, meetingsRes] = await Promise.allSettled([
        api.get("/admin/dashboard/"),
        api.get("/admin/meetings/"),
      ]);

      if (dashRes.status === "fulfilled" && dashRes.value.data) {
        const d = dashRes.value.data;
        const ov = d.overview || {};
        const tu = d.todayUsage || {};
        setStats({
          totalUsers: ov.totalUsers || 0,
          activeUsers: ov.activeUsers || 0,
          totalMeetings: ov.totalMeetings || 0,
          successful: ov.successfulTranscriptions || 0,
          failed: ov.failedTranscriptions || 0,
          processing: ov.processing || 0,
          audioHours: ov.totalAudioProcessedHours || 0,
        });
        setToday({
          newUsers: tu.newUsers || 0,
          meetings: tu.meetings || 0,
          successful: tu.successful || 0,
          failed: tu.failed || 0,
          audioHours: tu.audioProcessedHours || 0,
          aiRequests: tu.aiRequests || 0,
        });
      }

      if (meetingsRes.status === "fulfilled" && meetingsRes.value.data) {
        const mList = Array.isArray(meetingsRes.value.data.meetings)
          ? meetingsRes.value.data.meetings
          : Array.isArray(meetingsRes.value.data)
          ? meetingsRes.value.data
          : [];
        setMeetings(mList);
      }
    } catch (err) {
      console.error("Admin dashboard fetch error:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  async function handleReprocess(meetingId) {
    if (reprocessingId) return;
    setReprocessingId(meetingId);
    try {
      await api.post(`/meetings/${encodeURIComponent(meetingId)}/process/`);
      await fetchData();
    } catch (err) {
      console.error("Reprocess error:", err);
      alert(err.response?.data?.error || "Could not reprocess meeting.");
    } finally {
      setReprocessingId(null);
    }
  }

  const meetingsPerDay = getLast7DaysData(meetings);
  const maxCount = Math.max(1, ...meetingsPerDay.map((d) => d.count));
  const failedMeetings = meetings.filter((m) => m.status === "failed");
  const successRate =
    stats.totalMeetings > 0
      ? ((stats.successful / stats.totalMeetings) * 100).toFixed(1)
      : "0.0";

  return (
    <DashboardLayout title="Admin Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total users" value={formatNumber(stats.totalUsers)} icon="users" tone="blue" />
        <StatCard label="Active users" value={formatNumber(stats.activeUsers)} icon="activity" tone="green" />
        <StatCard label="Total meetings" value={formatNumber(stats.totalMeetings)} icon="file" tone="blue" />
        <StatCard label="Audio processed" value={`${formatNumber(stats.audioHours)} hrs`} icon="mic" tone="blue" />
        <StatCard label="Successful" value={formatNumber(stats.successful)} icon="check" tone="green" />
        <StatCard label="Failed" value={stats.failed} icon="alert" tone="red" />
        <StatCard label="Processing now" value={stats.processing} icon="clock" tone="yellow" />
        <StatCard label="Success rate" value={`${successRate}%`} icon="chart" tone="green" />
      </div>

      <div className="grid lg:grid-cols-3 gap-4 mt-6">
        <div className="lg:col-span-2 min-w-0 flex flex-col gap-4">
          {/* meetings chart */}
          <div className="flex-1 flex flex-col bg-white border border-gray-200 rounded-lg p-4">
            <h3 className="font-medium text-gray-900">Meetings processed — last 7 days</h3>
            <div className="flex-1 min-h-48 flex items-end gap-3 mt-6">
              {meetingsPerDay.map((d) => (
                <div key={d.day} className="flex-1 flex flex-col items-center justify-end h-full">
                  <span className="text-xs text-gray-600 mb-1">{d.count}</span>
                  <div
                    className="w-full max-w-10 bg-blue-700 rounded-t"
                    style={{ height: `${(d.count / maxCount) * 100}%` }}
                  />
                  <span className="text-xs text-gray-500 mt-2">{d.day}</span>
                </div>
              ))}
            </div>
          </div>

          {/* failed meetings */}
          <div className="bg-white border border-gray-200 rounded-lg">
            <div className="px-4 py-3 border-b border-gray-200">
              <h3 className="font-medium text-gray-900">Failed meetings</h3>
            </div>
            {failedMeetings.length === 0 ? (
              <p className="px-4 py-6 text-sm text-gray-500">No failed meetings right now.</p>
            ) : (
              <ul>
                {failedMeetings.map((m) => (
                  <li
                    key={m.id || m._id}
                    className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-t border-gray-100 first:border-t-0"
                  >
                    <div>
                      <p className="text-sm text-gray-900">{m.title}</p>
                      <p className="text-xs text-gray-500">
                        {m.owner}
                        {m.stage && ` · failed at ${m.stage}`} · {formatDate(m.date || m.createdAt)}
                      </p>
                      {m.error && <p className="text-xs text-red-600 mt-0.5">{m.error}</p>}
                    </div>
                    <button
                      onClick={() => handleReprocess(m.id || m._id)}
                      disabled={reprocessingId === (m.id || m._id)}
                      className="text-sm border border-gray-300 rounded px-3 py-1 hover:bg-gray-50 disabled:opacity-50"
                    >
                      {reprocessingId === (m.id || m._id) ? "Reprocessing..." : "Reprocess"}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* today */}
        <div className="space-y-4">
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <h3 className="font-medium text-gray-900">Today</h3>
            <dl className="mt-3 text-sm divide-y divide-gray-100">
              <Row label="New users" value={`+${today.newUsers}`} />
              <Row label="Meetings" value={today.meetings} />
              <Row label="Successful" value={today.successful} />
              <Row label="Failed" value={today.failed} />
              <Row label="Audio processed" value={`${today.audioHours} hrs`} />
            </dl>
          </div>
          <QuickActions
            actions={[
              { to: "/admin/users", icon: "users", tone: "blue", title: "Manage users", text: "Add, disable or remove accounts" },
              {
                to: "/admin/meetings",
                icon: "file",
                tone: "red",
                title: "Meetings",
                text: "Review and reprocess meetings",
                badge: failedMeetings.length || null,
              },
              { to: "/admin/logs", icon: "logs", tone: "gray", title: "Activity log", text: "Sign-ins and changes" },
              { to: "/admin/settings", icon: "settings", tone: "yellow", title: "System settings", text: "Limits and models" },
            ]}
          />
        </div>
      </div>
    </DashboardLayout>
  );
}

function Row({ label, value }) {
  return (
    <div className="flex justify-between py-2">
      <dt className="text-gray-600">{label}</dt>
      <dd className="text-gray-900 font-medium">{value}</dd>
    </div>
  );
}

export default AdminDashboard;
