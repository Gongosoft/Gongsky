import datetime

from collections import defaultdict

from atproto import models

from server import config
from server.logger import logger
from server.database import db, Post


def is_archive_post(record: 'models.AppBskyFeedPost.Record') -> bool:
    # Sometimes users will import old posts from Twitter/X which con flood a feed with
    # old posts. Unfortunately, the only way to test for this is to look an old
    # created_at date. However, there are other reasons why a post might have an old
    # date, such as firehose or firehose consumer outages. It is up to you, the feed
    # creator to weigh the pros and cons, amd and optionally include this function in
    # your filter conditions, and adjust the threshold to your liking.
    #
    # See https://github.com/MarshalX/bluesky-feed-generator/pull/21

    archived_threshold = datetime.timedelta(days=1)
    created_at = datetime.datetime.fromisoformat(record.created_at)
    now = datetime.datetime.now(datetime.UTC)

    return now - created_at > archived_threshold


def should_ignore_post(created_post: dict) -> bool:
    record = created_post['record']
    uri = created_post['uri']

    if config.IGNORE_ARCHIVED_POSTS and is_archive_post(record):
        logger.debug(f'Ignoring archived post: {uri}')
        return True

    if config.IGNORE_REPLY_POSTS and record.reply:
        logger.debug(f'Ignoring reply post: {uri}')
        return True

    return False


def operations_callback(ops: defaultdict) -> None:
    # Here we can filter, process, run ML classification, etc.
    # After our feed alg we can save posts into our DB
    # Also, we should process deleted posts to remove them from our DB and keep it in sync

    gongoids = {
        'did:plc:633zbag7eg7shs74fgquw72i',  # bassclefff
        'did:plc:ibqk5xejzve3ujnel46z5snh',  # bergbok
        'did:plc:nbm6qxu5lyy6gxpy4f5nnjay',  # bignoli
        'did:plc:kibxt4mr7tkdccoze4luh2hn',  # boardsofcanada
        'did:plc:7ulvkmr5hlpydtwwsfikwqqe',  # brux
        'did:plc:ac6fwtaajav6l6rn7lou6i4p',  # budderdog
        'did:plc:w6rcy4s7npt3lfsk5amsq25j',  # buttcharity
        'did:plc:mo6cw2r7aet2xjgyvf3dymb3',  # carlsagan
        'did:plc:nfsledmevxe7z4c4e6l3n3mv',  # colladeeral
        'did:plc:4r4zo3e5eoaovumbbtqkjl67',  # deoramusic
        'did:plc:un6rogvacaybr7fv7jnxawpt',  # desertp
        'did:plc:7gryrsxxbzlslrqhvdxojv3m',  # dragoneye
        'did:plc:cqcgjpubaiwxocme42n3r552',  # drawde
        'did:plc:32gyjmlsxmdsbc7axiro2hvo',  # gearomatic
        'did:plc:cmto3ttcys52ezrx7ia4vdht',  # gnome
        'did:plc:k6arep5d6kbtb7afw3arobpu',  # godliestcat
        'did:plc:vc6ee2s7hun4mp2rk2xshhej',  # greatsphynx
        'did:plc:ioowiwf4fd43nwyv3jun6v7x',  # greatzott
        'did:plc:w3kacqqlevxjbaf4ut4nez5v',  # guardison
        'did:plc:kcls2zetdhlejwhryxqhk3oi',  # hackerling
        'did:plc:shjwygp2angs3eraplso77eb',  # icarus
        'did:plc:prm766kbsu5vaz5rm6ycgkyf',  # ironchefbot
        'did:plc:5qbmebe7mmv2q7ptl3v7za22',  # karmalsauce
        'did:plc:kdeisu3yjw54bjl3cde24u35',  # kythuulu
        'did:plc:q5ap2dd2mmqzho45x6l3cdsz',  # lcolonq
        'did:plc:imsqhustqua3cfzbc7kulqm3',  # leon
        'did:plc:o6jnkzndgfhbr25wq4hfrkos',  # lichlegacy
        'did:plc:zn54c4xey3whkda3znpj7iub',  # llug
        'did:plc:etw53bnv46yyejvg2gw2o7s3',  # moths
        'did:plc:qa43jp2tvgs5sujuoh6hsbpm',  # muteberry
        'did:plc:5jzl7f7gx4ieexpbnbt6vbiz',  # nasticrimeboy
        'did:plc:c7bcst75zux23vyx3utataor',  # plorf
        'did:plc:edx5w2xejkeb55jf5vpvatau',  # raxxmus
        'did:plc:7ae2gyakrmwbo4r4gsxa3occ',  # rdsk
        'did:plc:3wzspq724pjhyyl5vj4frqkz',  # redvox
        'did:plc:ihxrl5toqs24m7wa5ve5jt7w',  # regaulity
        'did:plc:koodqifj6iijrjltrsgry52t',  # senecaa
        'did:plc:iweb77wwhtdkfhxbch6n4gpu',  # sloaneliest
        'did:plc:n5e2kmkrgcfez5os6loao26q',  # spritersresource
        'did:plc:wnwrypvuyrkauon3jj6skkws',  # stiegr
        'did:plc:k3ekfd6huc6jv2jwspjkemj6',  # sudzu97
        'did:plc:twyz6havoetonhvmgy2mnmj6',  # themonotonist
        'did:plc:bk3vpg34nie3aaxibp6c5q2k',  # vidyabum
        'did:plc:pmjpzdhhixh7mnauatxqbjn5',  # vinny
        'did:plc:ghun46bmvzjih7izlk5urdq5',  # zazzo
        'did:plc:xusek35mpuyap3uzmfzv65nl',  # zomo
    }

    posts_to_create = []
    for created_post in ops[models.ids.AppBskyFeedPost]['created']:
        author = created_post['author']
        record = created_post['record']

        post_with_images = isinstance(record.embed, models.AppBskyEmbedImages.Main)
        post_with_video = isinstance(record.embed, models.AppBskyEmbedVideo.Main)
        inlined_text = record.text.replace('\n', ' ')

        logger.debug(
            f'NEW POST '
            f'[CREATED_AT={record.created_at}]'
            f'[AUTHOR={author}]'
            f'[WITH_IMAGE={post_with_images}]'
            f'[WITH_VIDEO={post_with_video}]'
            f': {inlined_text}'
        )

        if should_ignore_post(created_post):
            continue

        if author in gongoids or 'gongo' in record.text.lower():
            reply_root = reply_parent = None
            if record.reply:
                reply_root = record.reply.root.uri
                reply_parent = record.reply.parent.uri

            post_dict = {
                'uri': created_post['uri'],
                'cid': created_post['cid'],
                'reply_parent': reply_parent,
                'reply_root': reply_root,
            }
            posts_to_create.append(post_dict)

    posts_to_delete = ops[models.ids.AppBskyFeedPost]['deleted']
    if posts_to_delete:
        post_uris_to_delete = [post['uri'] for post in posts_to_delete]
        Post.delete().where(Post.uri.in_(post_uris_to_delete)).execute()
        logger.debug(f'Deleted from feed: {len(post_uris_to_delete)}')

    if posts_to_create:
        with db.atomic():
            for post_dict in posts_to_create:
                Post.create(**post_dict)
        logger.debug(f'Added to feed: {len(posts_to_create)}')
