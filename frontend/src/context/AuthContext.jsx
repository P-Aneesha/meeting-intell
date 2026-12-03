
import { createContext, useContext, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function isAuthorized(user, role) {
  return Boolean(user && user.role === role);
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

  async function login(email, password, role) {
    const { data } = await api.post("/auth/login/", {
      email,
      password,
      role,
    });

    if (!data?.user) {
      throw new Error("Login response did not contain user details.");
    }

    const tokens = data.tokens || data;

    if (!tokens.access || !tokens.refresh) {
      throw new Error("Access or refresh token was not returned.");
    }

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
      profilePicture: data.user.profilePicture || "",
      avatar: data.user.profilePicture || "",
    };

    localStorage.setItem("user", JSON.stringify(loggedInUser));
    setUser(loggedInUser);

    return loggedInUser;
  }

  async function updateProfile(changes) {
    if (!user) {
      throw new Error("Please log in first.");
    }

    const payload = { ...changes };

    if ("avatar" in payload) {
      payload.profilePicture = payload.avatar;
      delete payload.avatar;
    }

    const { data } = await api.patch("/auth/profile/", payload);

    const updatedUser = {
      ...user,
      ...data.user,
      avatar: data.user.profilePicture || "",
      profilePicture: data.user.profilePicture || "",
    };

    localStorage.setItem("user", JSON.stringify(updatedUser));
    setUser(updatedUser);

    return updatedUser;
  }

  function logout() {
    const refreshToken = localStorage.getItem("refresh");

    if (refreshToken) {
      api.post("/auth/logout/", { refresh: refreshToken }).catch((error) => {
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
