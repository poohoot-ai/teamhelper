"use client";

import { createContext, useContext, useState } from "react";
import { accountEmail, initialPet, notifications as initialNotifications, type AppNotification, type Pet } from "../_mock/data";

/**
 * 목업 전용 화면 간 공유 상태. 새로고침하면 처음 값으로 돌아간다.
 * 실제 구현에서는 로그인 세션과 API 응답으로 교체한다.
 */
type MockState = {
  pet: Pet | null;
  /** 계정 존속 중 최초 등록 여부. 영구 삭제 후에도 남아 재등록을 막는다 (FR-005, FR-009) */
  everRegistered: boolean;
  /** 방금 탈퇴했는지 (로그인 화면 안내용, FR-004) */
  withdrawn: boolean;
  email: string;
  setEmail: (email: string) => void;
  notifications: AppNotification[];
  setNotifications: React.Dispatch<React.SetStateAction<AppNotification[]>>;
  login: () => void;
  signup: () => void;
  withdraw: () => void;
  savePet: (pet: Pet) => void;
  deletePet: () => void;
};

const Ctx = createContext<MockState | null>(null);

export function MockStateProvider({ children }: { children: React.ReactNode }) {
  const [pet, setPet] = useState<Pet | null>(initialPet);
  const [everRegistered, setEverRegistered] = useState(true);
  const [withdrawn, setWithdrawn] = useState(false);
  const [email, setEmail] = useState(accountEmail);
  const [notifications, setNotifications] = useState(initialNotifications);

  const reset = (next: Pet | null, justWithdrawn = false) => {
    setPet(next);
    setEverRegistered(next !== null);
    setWithdrawn(justWithdrawn);
    setNotifications(next ? initialNotifications : []);
  };

  const value: MockState = {
    pet,
    everRegistered,
    withdrawn,
    email,
    setEmail,
    notifications,
    setNotifications,
    login: () => reset(initialPet),
    signup: () => reset(null),
    withdraw: () => reset(null, true),
    savePet: (next) => {
      setPet(next);
      setEverRegistered(true);
    },
    deletePet: () => {
      setPet(null);
      setNotifications([]);
    },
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
