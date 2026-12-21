"use client";

import { createContext, useContext, useState } from "react";
import {
  activities as initialActivities,
  initialAccount,
  initialAlbums,
  initialNotifyEmail,
  initialPet,
  initialPosts,
  notifications as initialNotifications,
  type Account,
  type Activity,
  type Album,
  type AppNotification,
  type NotifyEmail,
  type Pet,
  type Post,
  type Provider,
} from "../_mock/data";

/**
 * 목업 전용 화면 간 공유 상태. 새로고침하면 처음 값으로 돌아간다.
 * 실제 구현에서는 로그인 세션과 API 응답으로 교체한다.
 */
type MockState = {
  pet: Pet | null;
  /** 방금 탈퇴했는지 (로그인 화면 안내용, FR-009) */
  withdrawn: boolean;
  account: Account;
  setAccount: React.Dispatch<React.SetStateAction<Account>>;
  notifyEmail: NotifyEmail | null;
  setNotifyEmail: React.Dispatch<React.SetStateAction<NotifyEmail | null>>;
  notifications: AppNotification[];
  setNotifications: React.Dispatch<React.SetStateAction<AppNotification[]>>;
  /** 통합 피드 게시물과 활동. 피드에서 승인한 활동일 변경을 캘린더·통계가 함께 쓴다 (FR-033, FR-068) */
  posts: Post[];
  setPosts: React.Dispatch<React.SetStateAction<Post[]>>;
  activities: Activity[];
  setActivities: React.Dispatch<React.SetStateAction<Activity[]>>;
  /** 일회성 앨범 작업 (P1, FR-060, FR-063). 목록 화면은 없다 */
  albums: Album[];
  addAlbum: (album: Omit<Album, "id" | "status" | "expiresAt">) => string;
  updateAlbum: (id: string, next: Partial<Album>) => void;
  /** 승인한 앨범을 만든다. 다른 화면으로 가도 계속 처리하고, 결과물이 준비된 뒤에만 완료 알림을 보낸다 */
  buildAlbum: (id: string) => void;
  /** 구글·카카오 간편로그인. 처음이면 반려동물이 없는 새 계정을 만든다 (FR-001, FR-005, FR-006) */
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
  const [posts, setPosts] = useState(initialPosts);
  const [activities, setActivities] = useState(initialActivities);
  const [albums, setAlbums] = useState(initialAlbums);

  const updateAlbum = (id: string, next: Partial<Album>) => setAlbums((xs) => xs.map((x) => (x.id === id ? { ...x, ...next } : x)));

  const start = (nextPet: Pet | null, nextAccount: Account, nextEmail: NotifyEmail | null) => {
    setPet(nextPet);
    setAccount(nextAccount);
    setNotifyEmail(nextEmail);
    setNotifications(nextPet ? initialNotifications.map((n) => (nextEmail ? n : { ...n, mail: "none" })) : []);
    setPosts(initialPosts);
    setActivities(initialActivities);
    setAlbums(initialAlbums);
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
    posts,
    setPosts,
    activities,
    setActivities,
    albums,
    addAlbum: (album) => {
      const id = `al${albums.length + 1}`;
      setAlbums((xs) => [...xs, { ...album, id, status: "review", expiresAt: null }]);
      return id;
    },
    updateAlbum,
    buildAlbum: (id) => {
      const title = albums.find((x) => x.id === id)?.title ?? "앨범";
      updateAlbum(id, { status: "processing" });
      setTimeout(() => {
        updateAlbum(id, { status: "done", expiresAt: "2026-12-11 14:30" });
        setNotifications((xs) => [
          { id: `n-${id}`, title: "요청한 앨범이 준비됐어요", body: `“${title}” · 12월 11일 14:30까지 내려받을 수 있어요.`, at: "2026-12-10 14:30", read: false, mail: "none", href: `/feed/album/${id}`, p1: true },
          ...xs.filter((x) => x.id !== `n-${id}`),
        ]);
      }, 3000);
    },
    socialLogin: (provider, isNew) =>
      isNew ? start(null, { provider, providerEmail: null }, null) : start(initialPet, { ...initialAccount, provider }, initialNotifyEmail),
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
