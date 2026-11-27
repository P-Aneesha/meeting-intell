
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import { useAuth } from "./AuthContext";
import api from "../services/api";
import { getMyEntitlements } from "../services/subscriptionApi";

const DataContext = createContext(null);

// --------------------------------------------------
// NORMALIZE BACKEND RESPONSES
// --------------------------------------------------

function today() {
  return new Date().toISOString().slice(0, 10);
}

function normalizeMeeting(meeting) {
  const seconds = Number(meeting.duration || 0);
  const rawStatus = String(meeting.status || "").toLowerCase();

  const processingStatuses = [
    "uploaded",
    "extracting_audio",
    "transcribing",
    "analyzing_conversation",
    "generating_analysis",
    "waiting_for_speaker_names",
  ];

  return {
    ...meeting,
    id: String(meeting._id || meeting.id || ""),
    title: meeting.title || "Untitled meeting",
    date: meeting.createdAt
      ? new Date(meeting.createdAt).toISOString().slice(0, 10)
      : today(),
    duration: Math.round(seconds / 60),
    speakers: Number(meeting.speakerCount || 0),
    status: processingStatuses.includes(rawStatus)
      ? "processing"
      : rawStatus,
    ownerId: meeting.userId || "",
  };
}

function normalizeAction(action = {}) {
  const rawStatus = String(action.status || "pending")
    .toLowerCase()
    .replaceAll("_", " ")
    .replaceAll("-", " ");

  const rawDue =
    action.calendarDate ||
    action.deadline ||
    action.due ||
    "";

  const due = /^\d{4}-\d{2}-\d{2}/.test(String(rawDue))
    ? String(rawDue).slice(0, 10)
    : rawDue;

  return {
    ...action,
    id: String(action._id || action.id || ""),
    meetingId: String(
      action.meetingId || action.meeting_id || ""
    ),
    ownerId: String(
      action.userId || action.ownerId || ""
    ),
    task:
      action.task ||
      action.title ||
      action.description ||
      "Untitled task",
    status:
      rawStatus === "in progress"
        ? "in progress"
        : rawStatus,
    assignee: action.assignee || "Unassigned",
    priority: String(action.priority || "medium").toLowerCase(),
    due: due || "TBD",
  };
}

// --------------------------------------------------
// DATA PROVIDER
// --------------------------------------------------

export function DataProvider({ children }) {
  const { user } = useAuth();

  const [apiMeetings, setApiMeetings] = useState([]);
  const [apiActions, setApiActions] = useState([]);

  const [meetingsLoaded, setMeetingsLoaded] = useState(false);
  const [actionsLoaded, setActionsLoaded] = useState(false);

  const [apiError, setApiError] = useState("");

  // Subscription entitlements from the backend.
  const [entitlements, setEntitlements] = useState(null);
  const [entitlementsLoaded, setEntitlementsLoaded] = useState(false);
  const [entitlementsError, setEntitlementsError] = useState("");

  // Admin-only local settings (used only on the admin settings page).
  const [settings, setSettings] = useState({
    monthlyLimit: 5,
    maxMinutes: 60,
    maxFileSizeMb: 100,
    retentionDays: 90,
    transcriptionModel: "whisper-large-v3",
    summaryModel: "llama-3.3-70b",
    maintenanceMode: false,
    emailNotifications: true,
  });

  // --------------------------------------------------
  // REFRESH ENTITLEMENTS
  // --------------------------------------------------

  async function refreshEntitlements() {
    if (!user) {
      setEntitlements(null);
      setEntitlementsLoaded(false);
      setEntitlementsError("");
      return null;
    }

    setEntitlementsLoaded(false);
    setEntitlementsError("");

    try {
      const result = await getMyEntitlements();

      setEntitlements(result);
      setEntitlementsError("");

      return result;
    } catch (error) {
      console.error(
        "Subscription entitlements API failed:",
        error.response?.data || error.message
      );

      setEntitlements(null);

      setEntitlementsError(
        error.response?.data?.error ||
          error.response?.data?.detail ||
          error.message ||
          "Could not load subscription information."
      );

      return null;
    } finally {
      setEntitlementsLoaded(true);
    }
  }

  // --------------------------------------------------
  // FETCH MEETINGS AND ACTIONS AFTER LOGIN
  // --------------------------------------------------

  useEffect(() => {
    if (!user) {
      setApiMeetings([]);
      setApiActions([]);
      setMeetingsLoaded(false);
      setActionsLoaded(false);
      setApiError("");
      return;
    }

    let cancelled = false;

    async function fetchDashboardData() {
      setMeetingsLoaded(false);
      setActionsLoaded(false);
      setApiError("");

      try {
        const response = await api.get("/meetings/");
        const payload = response.data;

        const meetings = Array.isArray(payload)
          ? payload
          : payload.meetings || payload.results || [];

        if (!Array.isArray(meetings)) {
          throw new Error(
            "The meetings API did not return a list."
          );
        }

        if (!cancelled) {
          setApiMeetings(meetings.map(normalizeMeeting));
          setMeetingsLoaded(true);
        }
      } catch (error) {
        console.error(
          "Meetings API failed:",
          error.response?.data || error.message
        );

        if (!cancelled) {
          setApiMeetings([]);

          setApiError(
            error.response?.data?.message ||
              error.response?.data?.error ||
              error.message ||
              "Could not load meetings from the backend."
          );

          setMeetingsLoaded(true);
        }
      }

      try {
        const response = await api.get("/actions/");
        const payload = response.data;

        const actions = Array.isArray(payload)
          ? payload
          : payload.items ||
            payload.actions ||
            payload.results ||
            [];

        if (!Array.isArray(actions)) {
          throw new Error(
            "The actions API did not return a list."
          );
        }

        if (!cancelled) {
          setApiActions(actions.map(normalizeAction));
          setActionsLoaded(true);
        }
      } catch (error) {
        console.error(
          "Action items API failed:",
          error.response?.data || error.message
        );

        if (!cancelled) {
          setApiActions([]);
          setActionsLoaded(true);
        }
      }
    }

    fetchDashboardData();

    return () => {
      cancelled = true;
    };
  }, [user?.email]);

  // --------------------------------------------------
  // FETCH ENTITLEMENTS AFTER LOGIN
  // --------------------------------------------------

  useEffect(() => {
    if (!user) {
      setEntitlements(null);
      setEntitlementsLoaded(false);
      setEntitlementsError("");
      return;
    }

    let cancelled = false;

    async function fetchEntitlements() {
      setEntitlementsLoaded(false);
      setEntitlementsError("");

      try {
        const result = await getMyEntitlements();

        if (!cancelled) {
          setEntitlements(result);
          setEntitlementsError("");
          setEntitlementsLoaded(true);
        }
      } catch (error) {
        console.error(
          "Subscription entitlements API failed:",
          error.response?.data || error.message
        );

        if (!cancelled) {
          setEntitlements(null);

          setEntitlementsError(
            error.response?.data?.error ||
              error.response?.data?.detail ||
              error.message ||
              "Could not load subscription information."
          );

          setEntitlementsLoaded(true);
        }
      }
    }

    fetchEntitlements();

    return () => {
      cancelled = true;
    };
  }, [user?.email]);

  // --------------------------------------------------
  // ACTION ITEM MANAGEMENT (all backed by real API)
  // --------------------------------------------------

  async function addAction(action) {
    const payload = {
      task: action.task,
      assignee: action.assignee || "Unassigned",
      deadline: action.due,
      calendarDate: action.due,
      meetingId: action.meetingId,
      meetingTitle: action.meetingTitle || "",
      status: "pending",
    };

    try {
      const response = await api.post(
        "/actions/",
        payload
      );

      const body = response.data;

      const savedAction =
        body?.item ||
        body?.action ||
        body?.data ||
        body;

      if (
        !savedAction ||
        typeof savedAction !== "object"
      ) {
        throw new Error(
          "The server did not return the saved action item."
        );
      }

      const normalized = normalizeAction(savedAction);

      if (!normalized.id) {
        const refreshed = await api.get("/actions/");

        const rows = Array.isArray(refreshed.data)
          ? refreshed.data
          : refreshed.data?.items ||
            refreshed.data?.actions ||
            refreshed.data?.results ||
            [];

        setApiActions(
          Array.isArray(rows)
            ? rows.map(normalizeAction)
            : []
        );

        return normalized;
      }

      setApiActions((previous) => [
        normalized,
        ...previous.filter(
          (item) => item.id !== normalized.id
        ),
      ]);

      return normalized;
    } catch (error) {
      console.error(
        "Adding action failed:",
        error.response?.data || error.message
      );

      throw error;
    }
  }

  async function updateAction(id, changes) {
    const payload = {};

    if (changes.status !== undefined) {
      payload.status = changes.status;
    }

    if (changes.task !== undefined) {
      payload.task = changes.task;
    }

    if (changes.assignee !== undefined) {
      payload.assignee = changes.assignee;
    }

    if (changes.due !== undefined) {
      payload.deadline = changes.due;
      payload.calendarDate = changes.due;
    }

    try {
      const response = await api.patch(
        `/actions/${encodeURIComponent(id)}/`,
        payload
      );

      const body = response.data;

      const returned =
        body?.item ||
        body?.action ||
        body?.data ||
        body;

      setApiActions((previous) =>
        previous.map((item) => {
          if (String(item.id) !== String(id)) {
            return item;
          }

          if (
            !returned ||
            typeof returned !== "object" ||
            (!returned._id &&
              !returned.id &&
              !returned.task &&
              !returned.status)
          ) {
            return normalizeAction({
              ...item,
              ...changes,
            });
          }

          return normalizeAction({
            ...item,
            ...returned,
            ...changes,
          });
        })
      );

      return true;
    } catch (error) {
      console.error(
        "Updating action failed:",
        error.response?.data || error.message
      );

      throw error;
    }
  }

  async function deleteAction(id) {
    try {
      await api.delete(
        `/actions/${encodeURIComponent(id)}/`
      );

      setApiActions((previous) =>
        previous.filter(
          (item) => String(item.id) !== String(id)
        )
      );

      return true;
    } catch (error) {
      console.error(
        "Deleting action failed:",
        error.response?.data || error.message
      );

      throw error;
    }
  }

  // --------------------------------------------------
  // MEETING MANAGEMENT
  // --------------------------------------------------

  async function deleteMeeting(id, message) {
    try {
      await api.delete(
        `/meetings/${encodeURIComponent(id)}/`
      );

      setApiMeetings((previousMeetings) =>
        previousMeetings.filter(
          (meeting) => meeting.id !== String(id)
        )
      );

      setApiActions((previousActions) =>
        previousActions.filter(
          (action) => action.meetingId !== String(id)
        )
      );

      await refreshEntitlements();

      return true;
    } catch (error) {
      console.error(
        "Backend meeting deletion failed:",
        error.response?.data || error.message
      );

      throw error;
    }
  }

  // --------------------------------------------------
  // REPROCESS / REFRESH MEETINGS
  // --------------------------------------------------

  async function refreshMeetings() {
    try {
      const response = await api.get("/meetings/");
      const payload = response.data;
      const meetings = Array.isArray(payload)
        ? payload
        : payload.meetings || payload.results || [];
      setApiMeetings(meetings.map(normalizeMeeting));
    } catch (err) {
      console.error("Refresh meetings failed:", err);
    }
  }

  async function reprocessMeeting(meetingId) {
    try {
      await api.post(`/meetings/${encodeURIComponent(meetingId)}/process/`);
      await refreshMeetings();
    } catch (err) {
      console.error("Reprocess meeting failed:", err);
      throw err;
    }
  }

  // --------------------------------------------------
  // SETTINGS (admin local settings — not stored in MongoDB)
  // --------------------------------------------------

  function updateSettings(newSettings) {
    setSettings(newSettings);
  }

  // --------------------------------------------------
  // CONTEXT VALUE
  // --------------------------------------------------

  const value = {
    // Settings (admin page local state only)
    settings,
    updateSettings,

    // Meetings and actions from the real backend.
    meetings: apiMeetings,
    actions: apiActions,
    users: [],
    updateUser: () => {},
    apiMeetings,
    apiActions,
    meetingsLoaded,
    actionsLoaded,
    apiError,

    // Action item CRUD.
    addAction,
    updateAction,
    deleteAction,

    // Meeting management.
    deleteMeeting,
    reprocessMeeting,
    refreshMeetings,

    // Subscription entitlements from the backend.
    entitlements,
    entitlementsLoaded,
    entitlementsError,
    refreshEntitlements,
  };

  return (
    <DataContext.Provider value={value}>
      {children}
    </DataContext.Provider>
  );
}

// --------------------------------------------------
// CUSTOM HOOKS
// --------------------------------------------------

export function useData() {
  return useContext(DataContext);
}

export function useMember() {
  const { user } = useAuth();

  const {
    apiMeetings,
    apiActions,
    meetingsLoaded,
    actionsLoaded,
    apiError,
    entitlements,
    entitlementsLoaded,
    entitlementsError,
    refreshEntitlements,
  } = useData();

  // Build the account object from the authenticated user + backend entitlements.
  const account = user
    ? {
        ...user,
        id: user.id || user._id,
        meetings: user.totalMeetings || 0,
        minutes: user.totalMinutesProcessed || 0,
        // Backend subscription is authoritative for plan.
        ...(entitlements && {
          plan: entitlements.plan,
        }),
      }
    : null;

  return {
    account,

    meetings: apiMeetings,
    actions: apiActions,

    meetingsLoaded,
    actionsLoaded,
    apiError,

    // Subscription information from the backend.
    entitlements,
    plan: entitlements?.plan || user?.plan || "free",
    limits: entitlements?.limits || null,
    features: entitlements?.features || null,
    usage: entitlements?.usage || null,

    entitlementsLoaded,
    entitlementsError,
    refreshEntitlements,
  };
}
