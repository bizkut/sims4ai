# Decompiled with unpyc3
import services
from sims4.gsi.dispatcher import GsiHandler
from sims4.gsi.schema import GsiGridSchema
imaginary_friend_schema = GsiGridSchema(label='Imaginary Friends')
imaginary_friend_schema.add_field('imaginary_friend_sim_id', label='Imaginary Friend Sim ID', width=2, unique_field=True)
imaginary_friend_schema.add_field('imaginary_friend_name', label='Imaginary Friend Name', width=2)
imaginary_friend_schema.add_field('child_sim_id', label='Child Sim ID', width=2)
imaginary_friend_schema.add_field('child_sim_name', label='Child Sim Name', width=2)
imaginary_friend_schema.add_field('imaginary_friend_status', label='Imaginary Friend Status', width=1)

@GsiHandler('imaginary_friends', imaginary_friend_schema)
def generate_imaginary_friends_view():
    imaginary_friends = []
    imaginary_friend_service = services.get_imaginary_friend_service()
    if imaginary_friend_service is not None:
        sim_info_manager = services.sim_info_manager()
        for (imaginary_friend_sim_id, child_sim_id) in imaginary_friend_service.get_imaginary_friends_and_children().items():
            imaginary_friend_sim_info = sim_info_manager.get(imaginary_friend_sim_id)
            child_sim_info = sim_info_manager.get(child_sim_id)
            if imaginary_friend_sim_info is not None and child_sim_info is not None:
                status = imaginary_friend_service.get_imaginary_friend_status(imaginary_friend_sim_id)
                friend_data = {'imaginary_friend_sim_id': str(imaginary_friend_sim_id), 'imaginary_friend_name': imaginary_friend_sim_info.full_name, 'child_sim_id': str(child_sim_id), 'child_sim_name': child_sim_info.full_name, 'imaginary_friend_status': status.name}
                imaginary_friends.append(friend_data)
    return imaginary_friends

