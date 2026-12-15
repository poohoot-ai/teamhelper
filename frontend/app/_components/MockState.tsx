"use client";

import { createContext, useContext, useState } from "react";
import {
  initialAccount,
  initialNotifyEmail,
  initialPet,
  notifications as initialNotifications,
  type Account,
  type AppNotification,
  type NotifyEmail,
  type Pet,
  type Provider,
  type ShareLink,
} from "../_mock/data";

/**
 * 목업 전용 화면 간 공유 상태. 새로고침하면 처음 값으로 돌아간다.
 * 실제 구현에서는 로그인 세션과 API 응답으로 교체한다.
 */
type MockState = {
  pet: Pet | null;
  /** 방금 탈퇴했는지 (로그인 화면 안내용, FR-059) */
  withdrawn: boolean;
  account: Account;
  setAccount: React.Dispatch<React.SetStateAction<Account>>;
  notifyEmail: NotifyEmail | null;
  setNotifyEmail: React.Dispatch<React.SetStateAction<NotifyEmail | null>>;
  notifications: AppNotification[];
  setNotifications: React.Dispatch<React.SetStateAction<AppNotification[]>>;
  /** 활성 공유 링크. 키는 photoShareKey·diaryShareKey로 만든다 (FR-023, FR-044) */
  shares: Record<string, ShareLink>;
  share: (key: string, link: ShareLink) => void;
  /** 공유 해제. 원본을 삭제할 때도 부른다 */
  unshare: (key: string) => void;
  login: () => void;
  signup: (email: string) => void;
  /** 소셜 로그인. 처음이면 이메일 없는 새 계정을 만든다 (FR-005, FR-006) */
  socialLogin: (provider: Provider, isNew: boolean) => void;
  withdraw: () => void;
  savePet: (pet: Pet) => void;
};

const Ctx = createContext<MockState | null>(null);

export function MockStateProvider({ children }: { children: React.ReactNode }) {
  const [pet, setPet] = useState<Pet | null>(initialPet);
  const [withdrawn, setWithdrawn] = useState(false);
  const [account, setAccount] = useState(initialAccount);
  const [notifyEmail, setNotifyEmail] = useState<NotifyEmail | null>(initialNotifyEmail);
  const [notifications, setNotifications] = useState(initialNotifications);
  const [shares, setShares] = useState<Record<string, ShareLink>>({});

  const start = (nextPet: Pet | null, nextAccount: Account, nextEmail: NotifyEmail | null) => {
    setPet(nextPet);
    setAccount(nextAccount);
    setNotifyEmail(nextEmail);
    setNotifications(nextPet ? initialNotifications.map((n) => (nextEmail ? n : { ...n, mail: "none" })) : []);
    setShares({});
    setWithdrawn(false);
  };

  const value: MockState = {
    pet,
    withdrawn,
    account,
    setAccount,
    notifyEmail,
    setNotifyEmail,
    notifications,
    setNotifications,
    shares,
    share: (key, link) => setShares((xs) => ({ ...xs, [key]: link })),
    unshare: (key) => setShares((xs) => Object.fromEntries(Object.entries(xs).filter(([k]) => k !== key))),
    login: () => start(initialPet, initialAccount, initialNotifyEmail),
    signup: (email) => start(null, { email, hasPassword: true, linked: [] }, null),
    socialLogin: (provider, isNew) => start(isNew ? null : initialPet, { email: null, hasPassword: false, linked: [provider] }, null),
    withdraw: () => {
      start(null, initialAccount, null);
      setWithdrawn(true);
    },
    savePet: setPet,
  };

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useMockState() {
  const v = useContext(Ctx);
  if (!v) throw new Error("MockStateProvider 안에서만 쓸 수 있어요.");
  return v;
}

/** 등록된 반려동물. AppShell이 미등록 상태를 먼저 걸러 주는 화면에서만 쓴다. */
export function usePet(): Pet {
  const { pet } = useMockState();
  if (!pet) throw new Error("등록된 반려동물이 없어요.");
  return pet;
}
