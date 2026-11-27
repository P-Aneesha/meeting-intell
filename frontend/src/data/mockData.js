// mockData.js
// All mock/demo records have been removed.
// This file is kept for backward compatibility with any imports
// but no longer contains fake data.

export const defaultSettings = {
  monthlyLimit: 5,
  maxMinutes: 60,
  maxFileSizeMb: 100,
  retentionDays: 90,
  transcriptionModel: "whisper-large-v3",
  summaryModel: "llama-3.3-70b",
  maintenanceMode: false,
  emailNotifications: true,
};

// All other exports below are intentionally empty.
// They were previously filled with demo records and have been removed
// to ensure only real MongoDB Atlas data is displayed in the application.

export const memberStats = {};
export const recentMeetings = [];
export const DEMO_PASSWORD = "";
export const users = [];
export const adminStats = {};
export const todayUsage = {};
export const meetingsPerDay = [];
export const meetings = [];
export const logs = [];
export const monthlyStats = [];
export const failureReasons = [];
