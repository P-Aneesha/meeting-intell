
import { createContext, useContext, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

// Check whether the saved user is authorized for the requested role.
export function isAuthorized(user, role) {
  if (!user || user.role !== role) return false;
  return true;
}

function getSavedUser() {
  try {
    return JSON.parse(localStorage.getItem("user"));
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(getSavedUser);

  // Login using the real Django backend.
  async function login(email, password, role) {
    const { data } = await api.post("/auth/login/", {
      email,
      password,
      role,
    });

    // Ensure the backend returned user details.
    if (!data?.user) {
      throw new Error(
        "Login response did not contain user details."
      );
    }

    // Django returns tokens inside data.tokens.
    const tokens = data.tokens || data;

    if (!tokens.access || !tokens.refresh) {
      throw new Error(
        "Login succeeded, but access or refresh tokens were not returned."
      );
    }

    // Check the account role before saving the session.
    if (data.user.role !== role) {
      throw new Error(
        `This account has the role "${data.user.role}". Please select the matching role.`
      );
    }

    localStorage.setItem("access", tokens.access);
    localStorage.setItem("refresh", tokens.refresh);

    const loggedInUser = {
      ...data.user,
      name: data.user.name || data.user.email?.split("@")[0] || "User",
    };

    localStorage.setItem("user", JSON.stringify(loggedInUser));
    setUser(loggedInUser);

    return loggedInUser;
  }

  // Update the signed-in user's profile.
  function updateProfile(changes) {
    const savedUser = getSavedUser();

    if (!savedUser) return;

    const next = { ...savedUser, ...changes };

    localStorage.setItem("user", JSON.stringify(next));
    setUser(next);
  }

  // Log out and clear the local session.
  function logout() {
    const refreshToken = localStorage.getItem("refresh");

    if (refreshToken) {
      api
        .post("/auth/logout/", { refresh: refreshToken })
        .catch((error) => {
          console.error("Backend logout failed:", error);
        });
    }

    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");

    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, login, logout, updateProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
