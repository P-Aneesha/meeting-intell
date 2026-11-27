import { useState, useEffect, useCallback } from "react";
import DashboardLayout from "../../layouts/DashboardLayout";
import StatCard from "../../components/StatCard";
import Panel from "../../components/Panel";
import BarChart from "../../components/BarChart";
import ProgressRow from "../../components/ProgressRow";
import api from "../../services/api";
import { formatNumber } from "../../utils/format";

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

function getMonthlyUserGrowth(users) {
  const map = {};
  const now = new Date();
  for (let i = 5; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    const monthKey = d.toLocaleString("default", { month: "short" });
    const yearMonth = d.toISOString().slice(0, 7);
    map[yearMonth] = { month: monthKey, newUsers: 0 };
  }
  for (const u of users) {
    const ym = (u.joined || u.createdAt || "").slice(0, 7);
    if (map[ym]) {
      map[ym].newUsers += 1;
    }
  }
  return Object.values(map);
}

function getMonthlyOverview(meetings, users) {
  const map = {};
  const now = new Date();
  for (let i = 5; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    const monthKey = d.toLocaleString("default", { month: "short" });
    const yearMonth = d.toISOString().slice(0, 7);
    map[yearMonth] = { month: monthKey, newUsers: 0, meetings: 0, audioHours: 0 };
  }
  for (const u of users) {
    const ym = (u.joined || u.createdAt || "").slice(0, 7);
    if (map[ym]) map[ym].newUsers += 1;
  }
  for (const m of meetings) {
    const ym = (m.date || m.createdAt || "").slice(0, 7);
    if (map[ym]) {
      map[ym].meetings += 1;
      const secs = Number(m.duration || 0) * 60;
      map[ym].audioHours += Math.round(secs / 3600);
    }
  }
  return Object.values(map);
}

function getFailureReasons(meetings) {
  const counts = {};
  for (const m of meetings) {
    if (m.status === "failed") {
      const reason = m.error || m.failureReason || m.stage || "Processing error";
      counts[reason] = (counts[reason] || 0) + 1;
    }
  }
  const result = Object.entries(counts).map(([reason, count]) => ({ reason, count }));
  return result.length > 0 ? result : [{ reason: "No failures recorded", count: 0 }];
}

function AnalyticsPage() {
  const [users, setUsers] = useState([]);
  const [meetings, setMeetings] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const [uRes, mRes, aRes, dRes] = await Promise.allSettled([
        api.get("/admin/users/"),
        api.get("/admin/meetings/"),
        api.get("/admin/analytics/"),
        api.get("/admin/dashboard/"),
      ]);

      if (uRes.status === "fulfilled" && uRes.value.data) {
        setUsers(
          Array.isArray(uRes.value.data.users)
            ? uRes.value.data.users
            : Array.isArray(uRes.value.data)
            ? uRes.value.data
            : []
        );
      }
      if (mRes.status === "fulfilled" && mRes.value.data) {
        setMeetings(
          Array.isArray(mRes.value.data.meetings)
            ? mRes.value.data.meetings
            : Array.isArray(mRes.value.data)
            ? mRes.value.data
            : []
        );
      }
      if (aRes.status === "fulfilled" && aRes.value.data) {
        setAnalytics(aRes.value.data);
      }
      if (dRes.status === "fulfilled" && dRes.value.data) {
        setDashboard(dRes.value.data);
      }
    } catch (err) {
      console.error("Analytics fetch error:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const overview = dashboard?.overview || {};
  const todayUsage = dashboard?.todayUsage || {};
  const processingAnalytics = analytics?.processingAnalytics || {};
  const aiAnalytics = analytics?.aiAnalytics || {};

  const totalMeetings = overview.totalMeetings || meetings.length || 0;
  const successful = overview.successfulTranscriptions ?? processingAnalytics.successful ?? 0;
  const failed = overview.failedTranscriptions ?? processingAnalytics.failed ?? 0;
  const processing = overview.processing ?? processingAnalytics.processing ?? 0;

  const successRate =
    totalMeetings > 0 ? ((successful / totalMeetings) * 100).toFixed(1) : "0.0";

  const avgMinutes =
    meetings.length > 0
      ? Math.round(
          meetings.reduce((sum, m) => sum + (Number(m.duration) || 0), 0) /
            meetings.length
        )
      : 0;

  const activeUsers = overview.activeUsers || 0;
  const totalUsers = overview.totalUsers || users.length || 0;

  const topUsers = [...users]
    .sort((a, b) => (b.minutes || 0) - (a.minutes || 0))
    .slice(0, 5);
  const maxUserMinutes = topUsers[0]?.minutes || 1;

  const meetingsPerDay = getLast7DaysData(meetings);
  const monthlyStats = getMonthlyUserGrowth(users);
  const failureReasons = getFailureReasons(meetings);
  const maxFailures = Math.max(1, ...failureReasons.map((r) => r.count));
  const monthlyOverview = getMonthlyOverview(meetings, users);

  return (
    <DashboardLayout title="Analytics">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Success rate" value={`${successRate}%`} />
        <StatCard label="Avg. meeting length" value={`${avgMinutes} min`} />
        <StatCard
          label="Active users"
          value={formatNumber(activeUsers)}
          hint={`of ${formatNumber(totalUsers)} total`}
        />
        <StatCard label="Meetings today" value={todayUsage.meetings || 0} />
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mt-6">
        <Panel title="Meetings processed — last 7 days" className="min-w-0">
          <div className="px-4 pb-4">
            <BarChart data={meetingsPerDay} labelKey="day" valueKey="count" />
          </div>
        </Panel>
        <Panel title="New users per month" className="min-w-0">
          <div className="px-4 pb-4">
            <BarChart data={monthlyStats} labelKey="month" valueKey="newUsers" />
          </div>
        </Panel>
      </div>

      <div className="grid lg:grid-cols-3 gap-4 mt-6">
        <Panel title="Processing outcomes">
          <div className="p-4 space-y-4">
            <ProgressRow
              label="Successful"
              value={successful}
              max={totalMeetings || 1}
              display={formatNumber(successful)}
            />
            <ProgressRow
              label="Failed"
              value={failed}
              max={totalMeetings || 1}
              display={formatNumber(failed)}
            />
            <ProgressRow
              label="Processing"
              value={processing}
              max={totalMeetings || 1}
              display={formatNumber(processing)}
            />
          </div>
        </Panel>

        <Panel title="Top users by minutes">
          <div className="p-4 space-y-4">
            {topUsers.length === 0 ? (
              <p className="text-sm text-gray-500">No user activity yet.</p>
            ) : (
              topUsers.map((u) => (
                <ProgressRow
                  key={u.id || u._id}
                  label={u.name || u.email}
                  value={u.minutes || 0}
                  max={maxUserMinutes}
                  display={`${u.minutes || 0} min`}
                />
              ))
            )}
          </div>
        </Panel>

        <Panel title="Failure reasons">
          <div className="p-4 space-y-4">
            {failureReasons.map((r) => (
              <ProgressRow
                key={r.reason}
                label={r.reason}
                value={r.count}
                max={maxFailures}
              />
            ))}
          </div>
        </Panel>
      </div>

      <Panel title="Monthly overview" className="mt-6">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-gray-500">
              <tr>
                <th className="px-4 py-2 font-normal">Month</th>
                <th className="px-4 py-2 font-normal">New users</th>
                <th className="px-4 py-2 font-normal">Meetings</th>
                <th className="px-4 py-2 font-normal">Audio hours</th>
              </tr>
            </thead>
            <tbody>
              {monthlyOverview.map((m) => (
                <tr key={m.month} className="border-t border-gray-100">
                  <td className="px-4 py-2.5 text-gray-900">{m.month}</td>
                  <td className="px-4 py-2.5 text-gray-600">
                    {formatNumber(m.newUsers)}
                  </td>
                  <td className="px-4 py-2.5 text-gray-600">
                    {formatNumber(m.meetings)}
                  </td>
                  <td className="px-4 py-2.5 text-gray-600">
                    {formatNumber(m.audioHours)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
        <StatCard
          label="AI requests today"
          value={formatNumber(todayUsage.aiRequests || 0)}
        />
        <StatCard
          label="Audio today"
          value={`${todayUsage.audioHours || todayUsage.audioProcessedHours || 0} hrs`}
        />
        <StatCard
          label="Audio all time"
          value={`${formatNumber(overview.totalAudioProcessedHours || 0)} hrs`}
        />
        <StatCard
          label="AI Queries total"
          value={formatNumber(aiAnalytics.askMeetingQueries || 0)}
        />
      </div>
    </DashboardLayout>
  );
}

export default AnalyticsPage;
