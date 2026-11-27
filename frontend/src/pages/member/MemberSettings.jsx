import DashboardLayout from "../../layouts/DashboardLayout";
import ProfilePanel from "../../components/ProfilePanel";
import PasswordPanel from "../../components/PasswordPanel";
import { useAuth } from "../../context/AuthContext";

function MemberSettings() {
  const { updateProfile } = useAuth();

  return (
    <DashboardLayout title="Settings">
      <div className="mb-6">
        <h2 className="text-xl font-semibold text-gray-900">Settings</h2>
        <p className="text-sm text-gray-500">Manage your profile photo, name and password.</p>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <ProfilePanel
          roleLabel="Member"
          onSave={(name) => updateProfile({ name })}
          onPhotoChange={(avatar) => updateProfile({ avatar })}
        />
        <PasswordPanel />
      </div>
    </DashboardLayout>
  );
}

export default MemberSettings;
