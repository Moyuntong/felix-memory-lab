from memory import Lab


def demo():
    lab = Lab()
    p = lab.scope("editor", "海风画册", private=True)
    p.record("手机", "装订", "骑马钉", confirmed=True)
    p.record("桌面", "印量", "500 本", confirmed=True)
    seen = p.snapshot()
    p.save("工艺单", "采用骑马钉", seen, ["装订"])
    p.save("配送单", "共发 500 本", seen, ["印量"])
    p.save("综合报价", "骑马钉 × 500 本", seen, ["装订", "印量"])
    p.save("旧版摘要", "首版制作方案", seen)

    def show(step):
        print("\n" + step)
        print("当前装订", p.snapshot().get("装订", (None, "待确认"))[1])
        for name in ["工艺单", "配送单", "综合报价", "旧版摘要"]:
            status, body = p.read(name)
            print(f"  {name} · {status}   {body or '—'}")

    show("01  手机和桌面分别确认了装订与印量")
    p.record("邮件", "装订", "线装", confirmed=False)
    show("02  有人提议线装，尚未批准")
    version = p.record("平板", "装订", "胶装", confirmed=True)
    show("03  平板确认改为胶装")
    p.withdraw(version)
    show("04  撤回胶装，旧决定会自动恢复吗？")
    lab.db.close()


if __name__ == "__main__":
    demo()
